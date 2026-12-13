import ast
import py_compile
import unittest
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1] / "app"
REPO_DIR = APP_DIR / "repositories"


class RepositoryLayerTests(unittest.TestCase):
    def test_all_backend_python_files_compile(self) -> None:
        py_files = sorted(APP_DIR.rglob("*.py"))
        self.assertGreater(len(py_files), 0)
        for path in py_files:
            py_compile.compile(str(path), doraise=True)

    @unittest.skipUnless(
        (REPO_DIR / "__init__.py").exists(),
        "Bỏ qua khi nhánh repository-layer chưa được merge vào nhánh hiện tại.",
    )
    def test_all_six_entity_repositories_inherit_base_repository(self) -> None:
        expected = {
            "UserRepository",
            "StationRepository",
            "ChargerRepository",
            "ReservationRepository",
            "SessionRepository",
            "PaymentRepository",
        }
        found: dict[str, list[str]] = {}
        for path in sorted(REPO_DIR.glob("*_repository.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in tree.body:
                if isinstance(node, ast.ClassDef):
                    bases = []
                    for base in node.bases:
                        if isinstance(base, ast.Subscript) and isinstance(base.value, ast.Name):
                            bases.append(base.value.id)
                        elif isinstance(base, ast.Name):
                            bases.append(base.id)
                    found[node.name] = bases

        self.assertEqual(set(found.keys()), expected)
        for repo_name, bases in found.items():
            self.assertIn(
                "BaseRepository",
                bases,
                f"{repo_name} phải kế thừa BaseRepository",
            )

    @unittest.skipUnless(
        (REPO_DIR / "__init__.py").exists(),
        "Bỏ qua khi nhánh repository-layer chưa được merge vào nhánh hiện tại.",
    )
    def test_no_raw_sqlalchemy_select_outside_repositories_and_db_setup(self) -> None:
        target_files = [
            APP_DIR / "deps.py",
            APP_DIR / "seed.py",
            *(APP_DIR / "routers").glob("*.py"),
            *(APP_DIR / "services").glob("*.py"),
        ]
        for path in target_files:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    self.assertNotEqual(
                        node.func.id,
                        "select",
                        f"Phát hiện gọi select() trực tiếp ngoài repositories tại {path.name}",
                    )
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    if isinstance(node.func.value, ast.Name) and node.func.value.id == "db":
                        self.assertNotIn(
                            node.func.attr,
                            {"get", "scalar", "scalars", "execute", "delete"},
                            f"Phát hiện truy vấn db.{node.func.attr}() trực tiếp ngoài repositories tại {path.name}",
                        )


if __name__ == "__main__":
    unittest.main()
