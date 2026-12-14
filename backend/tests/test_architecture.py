"""Kiểm tra kiến trúc FastAPI thuần của backend.

Thay cho ``test_repository_layer.py`` cũ (đã xoá cùng lớp Repository): bảo đảm
mã nguồn giữ đúng ranh giới tầng và không quay lại mô hình lai Spring Boot.

Quy ước:
- ``app/db/queries/*`` là nơi chính của các câu truy vấn đọc (``select(...)``).
- Router KHÔNG được gọi ``select()`` / ``db.execute()`` — chỉ gọi service/query.
- Service được phép ``db.scalar(select(...).with_for_update())`` để khoá hàng
  (``SELECT ... FOR UPDATE``): đây là quyết định giao dịch, không phải truy vấn đọc.
- Không còn thư mục ``app/repositories`` và không khởi tạo ``*Repository(db)``.
"""

import ast
import py_compile
import unittest
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
APP_DIR = BACKEND_DIR / "app"
QUERY_DIR = APP_DIR / "db" / "queries"

RAW_QUERY_CALLS = {"get", "scalar", "scalars", "execute", "delete", "flush", "commit"}


def _parse(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def _add_calls(tree: ast.Module) -> list[str]:
    """Tên hàm được gọi dạng ``db.add(...)`` / ``session.add_all(...)``."""
    names: list[str] = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id in {"db", "session"}
            and node.func.attr in {"add", "add_all"}
        ):
            names.append(f"{node.func.value.id}.{node.func.attr}")
    return names


class FastApiArchitectureTests(unittest.TestCase):
    def test_all_backend_python_files_compile(self) -> None:
        py_files = sorted(APP_DIR.rglob("*.py"))
        self.assertGreater(len(py_files), 0)
        for path in py_files:
            py_compile.compile(str(path), doraise=True)

    def test_repository_layer_removed(self) -> None:
        self.assertFalse(
            (APP_DIR / "repositories").exists(),
            "app/repositories phải được xoá: kiến trúc dùng app/db/queries thuần FastAPI",
        )

    def test_no_repository_class_instantiation_outside_queries(self) -> None:
        targets = [
            *(APP_DIR / "routers").glob("*.py"),
            *(APP_DIR / "services").glob("*.py"),
            APP_DIR / "deps.py",
            APP_DIR / "seed.py",
            APP_DIR / "main.py",
        ]
        for path in targets:
            tree = _parse(path)
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                func = node.func
                if isinstance(func, ast.Name) and func.id.endswith(
                    ("Repository", "Store")
                ):
                    self.fail(
                        f"{path.name} còn khởi tạo lớp {func.id}(...) — "
                        "hãy dùng hàm trong app.db.queries"
                    )

    def test_routers_do_not_query_database_directly(self) -> None:
        """Router chỉ điều phối: không tự viết select(), không gọi db.execute()."""
        for path in (APP_DIR / "routers").glob("*.py"):
            tree = _parse(path)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    self.assertNotEqual(
                        node.func.id,
                        "select",
                        f"Router {path.name} không được tự viết select(); hãy gọi service",
                    )
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    owner = node.func.value
                    if isinstance(owner, ast.Name) and owner.id == "db":
                        self.assertNotIn(
                            node.func.attr,
                            {"get", "scalar", "scalars", "execute", "commit"},
                            f"Router {path.name} gọi db.{node.func.attr}() trực tiếp — "
                            "hãy chuyển vào app.db.queries hoặc service",
                        )

    def test_services_use_queries_and_for_update_locks(self) -> None:
        """Service không gọi db.execute(); mọi ``select()`` trong service phải kèm khoá hàng."""
        for path in (APP_DIR / "services").glob("*.py"):
            tree = _parse(path)
            # Các nút select() đã được bọc bởi select(...).with_for_update().
            locked: set[int] = set()
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "with_for_update"
                ):
                    for inner in ast.walk(node.func.value):
                        locked.add(id(inner))
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "db"
                ):
                    self.assertNotIn(
                        node.func.attr,
                        {"execute", "scalars", "get"},
                        f"{path.name} nên dùng app.db.queries thay db.{node.func.attr}()",
                    )
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    if node.func.id != "select":
                        continue
                    self.assertIn(
                        id(node),
                        locked,
                        f"{path.name}:{node.lineno} dùng select() trần — chỉ được dùng "
                        "select(...).with_for_update() cho khoá hàng",
                    )

    def test_transaction_helper_exists(self) -> None:
        path = APP_DIR / "db" / "transaction.py"
        self.assertTrue(
            path.exists(), "Thiếu app/db/transaction.py (thay @Transactional)"
        )
        names = {
            node.name
            for node in _parse(path).body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        self.assertIn("transaction", names)

    def test_queries_package_covers_six_tables(self) -> None:
        expected = {
            "users.py",
            "stations.py",
            "chargers.py",
            "reservations.py",
            "sessions.py",
            "payments.py",
        }
        found = {path.name for path in QUERY_DIR.glob("*.py")}
        self.assertTrue(
            expected.issubset(found),
            f"Thiếu module truy vấn: {sorted(expected - found)}",
        )


if __name__ == "__main__":
    unittest.main()
