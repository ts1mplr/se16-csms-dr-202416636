# Danh mục Tài liệu Kỹ thuật — CSMS

Tài liệu này tổng hợp và lập chỉ mục toàn bộ tài liệu kỹ thuật hiện có trong repository `csms` (Dòng 47 checklist), giúp tra cứu nhanh theo từng mảng: tổng quan, kiến trúc/UML, thiết kế backend & API, design patterns, kiểm thử và hướng dẫn build/demo.

> 🌐 **Bản demo đã triển khai công khai: <https://csms.anhduclee.io.vn>** — xem chi tiết tại [`demo-and-accounts.md`](./demo-and-accounts.md) và [`deploy-environment.md`](./deploy-environment.md).

---

## 1. Thống kê tổng quan tài liệu hiện có

| Nhóm tài liệu | Số lượng | Đường dẫn |
| --- | :---: | --- |
| **Tài liệu gốc & Đặc tả hệ thống** | 2 file `.md` | `README.md`, `AGENTS.md` |
| **Thành viên & Đóng góp** | 1 file `.md` | `docs/contributions.md` |
| **Kiến trúc, UML & Quản lý Sprint (`docs/`)** | 5 file `.md` | `docs/README.md`, `docs/sprint-backlogs.md`, `docs/uml-diagrams.md`, `docs/component-diagram.md`, `docs/backend-design.md` |
| **API & Giao tiếp hệ thống** | 1 file `.md` + Swagger UI | `docs/api-reference.md`, <https://csms.anhduclee.io.vn/docs> *(bản public)* |
| **Design Patterns (`docs/`)** | 4 file `.md` | `docs/design-patterns.md`, `docs/design-pattern-singleton.md`, `docs/design-pattern-strategy.md`, `docs/design-patterns-fastapi.md` |
| **Kiểm thử (`docs/` & `tests/`)** | 4 file `.md` + 2 script `.py` | `docs/test-overview.md`, `docs/test-scenario.md`, `docs/test-execution-report.md`, `tests/README.md`, `tests/smoke/test_csms_e2e.py`, `backend/tests/` |
| **Build, Triển khai & Demo (`docs/` & gốc)** | 2 file `.md` + 4 file cấu hình/script | `docs/build.md`, `docs/demo-and-accounts.md`, `compose.yaml`, `.env.example`, `Makefile`, `scripts/build.ps1` |
| **Tổng cộng** | **19 file `.md`** *(+ file cấu hình/script/test)* | Phủ đầy đủ BE, FE, DB, UML, Test, Build và Demo |

---

## 2. Danh mục chi tiết theo phân nhóm

### 2.1 Tài liệu gốc & Đặc tả nghiệp vụ

| Tài liệu | Đường dẫn | Nội dung tóm tắt |
| --- | --- | --- |
| **README chính của dự án** | [`README.md`](../README.md) | Giới thiệu tính năng CSMS, tech stack, cấu trúc thư mục, hướng dẫn chạy Docker/local, biến môi trường, schema 6 bảng và bảng danh sách endpoint tóm tắt. |
| **Thành viên, vai trò & Đóng góp** | [`docs/contributions.md`](./contributions.md) | 8 thành viên, vai trò (Lê Anh Đức — **Trưởng nhóm kiêm DevOps**), phân công đầu việc theo checklist, thống kê commit thực tế từ Git và tài khoản demo. |
| **Đặc tả kiến trúc & Use Case** | [`AGENTS.md`](../AGENTS.md) | Tài liệu đặc tả gốc: 6 bảng PostgreSQL, công thức tính phí VND, 9 Use Case (`UC-01`..`UC-09`), 8 trường hợp biên (`EB-01`..`EB-08`) và yêu cầu giao diện Frontend. |

### 2.2 Quản lý Sprint, Kiến trúc & Sơ đồ UML

| Tài liệu | Đường dẫn | Nội dung tóm tắt |
| --- | --- | --- |
| **Mục lục tài liệu kỹ thuật** | [`docs/README.md`](./README.md) | Tài liệu tổng hợp và thống kê toàn bộ hệ thống tài liệu của dự án. |
| **Sprint Backlogs** | [`docs/sprint-backlogs.md`](./sprint-backlogs.md) | Phân rã backlog cho Sprint 1 và Sprint 2 theo tiến độ nhóm. |
| **UML Diagrams (Tổng hợp)** | [`docs/uml-diagrams.md`](./uml-diagrams.md) | Kiến trúc 3 tầng tổng quan, sơ đồ khối hệ thống và bảng điều phối 6 loại sơ đồ UML. |
| **Component, Deployment & Sequence** | [`docs/component-diagram.md`](./component-diagram.md) | Sơ đồ thành phần BE/FE, sơ đồ triển khai Docker Compose và biểu đồ tuần tự các luồng nghiệp vụ chính. |
| **Thiết kế Backend** | [`docs/backend-design.md`](./backend-design.md) | Thiết kế chi tiết các tầng `models`, `schemas`, `routers`, `services`, `deps`, `security` và cơ chế khóa `SELECT ... FOR UPDATE`. |
| **Tài liệu REST API** | [`docs/api-reference.md`](./api-reference.md) | Đặc tả chi tiết request/response, mã lỗi HTTP và payload mẫu cho toàn bộ endpoint Backend. |

### 2.3 Design Patterns

| Tài liệu | Đường dẫn | Nội dung tóm tắt |
| --- | --- | --- |
| **Tổng hợp Design Patterns** | [`docs/design-patterns.md`](./design-patterns.md) | Bảng tổng hợp 7 pattern/kiến trúc áp dụng trong CSMS kèm vị trí mã nguồn thực tế. |
| **Spring Boot → FastAPI** | [`docs/design-patterns-fastapi.md`](./design-patterns-fastapi.md) | **Ghi chú quan trọng:** giải thích các mục trong file Excel mẫu (viết cho Spring Boot + MySQL) không có tương đương 1-1 ở FastAPI, bảng ánh xạ 14 khái niệm, và lý do không dùng Repository/Observer kiểu Spring. |
| **Singleton Pattern** | [`docs/design-pattern-singleton.md`](./design-pattern-singleton.md) | Phân tích áp dụng Singleton trong CSMS (`Settings`, `AsyncEngine`, `AsyncSessionLocal`, `ticker_loop`). |
| **Strategy Pattern** | [`docs/design-pattern-strategy.md`](./design-pattern-strategy.md) | Hiện thực thực tế Strategy Pattern bằng `Protocol` trong `services/refund.py` (4 chiến lược hoàn cọc) + hướng mở rộng cho `settle_session`. |

### 2.4 Kiểm thử & Báo cáo thực thi

| Tài liệu | Đường dẫn | Nội dung tóm tắt |
| --- | --- | --- |
| **Tổng quan kiểm thử** | [`docs/test-overview.md`](./test-overview.md) | Chiến lược kiểm thử 3 lớp (Static/Build, API/Unit, E2E/UI) và bảng điều phối các đầu mục kiểm thử của nhóm. |
| **Kịch bản kiểm thử E2E** | [`docs/test-scenario.md`](./test-scenario.md) | 3 kịch bản kiểm thử liên phân hệ (`E2E-1`, `E2E-2`, `E2E-3`), bảng quy đổi tiền và tiêu chí Pass/Fail. |
| **Báo cáo thực thi kiểm thử** | [`docs/test-execution-report.md`](./test-execution-report.md) | Số liệu Pass / Fail / Blocked thực tế từ kiểm tra `compileall`, `pytest` (`8 passed` trong `tests/smoke/`), `oxlint` (`0 errors, 6 warnings`) và `tsc -b && vite build`. |
| **Hướng dẫn chạy bộ test** | [`tests/README.md`](../tests/README.md) | Hướng dẫn cài `.venv` và chạy kiểm thử tự động trong `tests/smoke/`. |
| **Bộ test tự động API E2E** | [`tests/smoke/test_csms_e2e.py`](../tests/smoke/test_csms_e2e.py) | Kịch bản kiểm thử tự động bằng `pytest` + `httpx` trên FastAPI và PostgreSQL thật (8 ca). |
| **Unit test & kiến trúc** | [`backend/tests/`](../backend/tests/) | `test_pricing.py` (4 ca), `test_architecture.py` (7 ca — cấm Repository Pattern, cấm router tự `select()`), `test_refund_strategy.py` (5 ca — Strategy hoàn cọc + guest token). |

### 2.5 Build, Triển khai & Demo

| Tài liệu / Cấu hình | Đường dẫn | Nội dung tóm tắt |
| --- | --- | --- |
| **Hướng dẫn Build** | [`docs/build.md`](./build.md) | Hướng dẫn build & verify bằng Docker Compose, `Makefile`, `scripts/build.ps1` và kiểm tra cục bộ BE/FE. |
| **Link Demo & Tài khoản** | [`docs/demo-and-accounts.md`](./demo-and-accounts.md) | **Bản public: <https://csms.anhduclee.io.vn>**; địa chỉ/cổng local (`5173`, `8000`, `8001`), tài khoản Admin (`admin` / `123456`), cách tạo User, luồng Guest và danh sách 14 trạm / 38 trụ seed. |
| **Môi trường Deploy** | [`docs/deploy-environment.md`](./deploy-environment.md) | Môi trường public (domain, HTTPS, Nginx proxy), Docker Compose, Dev và biến môi trường. |
| **Deployment Guide** | [`docs/deployment-guide.md`](./deployment-guide.md) | Quy trình triển khai, checklist kiểm tra sau triển khai (bao gồm bản public đã kiểm chứng). |
| **Docker Compose & Env** | [`compose.yaml`](../compose.yaml), [`.env.example`](../.env.example) | Định nghĩa 3 dịch vụ `db`, `backend`, `frontend` và các biến môi trường mặc định. |
| **Build Automation** | [`Makefile`](../Makefile), [`scripts/build.ps1`](../scripts/build.ps1) | Các lệnh tự động kiểm tra backend, frontend và dựng Docker stack. |

---

## 3. Ghi chú mở rộng

- Một số tài liệu thành phần khác do các thành viên trong nhóm phụ trách riêng (như Use Case Diagram, Activity Diagram, Class Diagram, Test Plan, Functional/UI/Integration Test Cases, Test Data) sẽ được bổ sung liên kết trực tiếp vào các bảng tổng hợp tương ứng ngay sau khi các nhánh đó được gộp vào `main`.
- Tài liệu API tương tác OpenAPI/Swagger luôn được FastAPI sinh tự động theo mã nguồn mới nhất tại <https://csms.anhduclee.io.vn/docs> (bản public) hoặc `http://localhost:8000/docs` khi chạy backend cục bộ.
- **Kiến trúc Data Access:** từ 14/12/2026 backend dùng `app/db/queries/` (hàm async nhận `AsyncSession`) thay cho `app/repositories/` — xem [`design-patterns-fastapi.md`](./design-patterns-fastapi.md). Mọi tài liệu còn nhắc `lookups.py` hoặc `repositories/` đều là tài liệu cũ cần bỏ qua.
- **Triển khai:** hệ thống **đã được deploy công khai** tại <https://csms.anhduclee.io.vn>. Mọi tài liệu chỉ nêu `localhost` là hướng dẫn cục bộ/dự phòng, không phải phạm vi duy nhất.
