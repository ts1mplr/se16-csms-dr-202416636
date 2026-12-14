# Tổng quan kiểm thử — CSMS

Tài liệu này là mục tổng hợp chung cho phần **Test** (Dòng 15 checklist), mô tả chiến lược kiểm thử, phân tầng kiểm thử, cấu trúc thư mục `tests/` và danh mục các tài liệu kiểm thử thành phần trong dự án CSMS.

---

## 1. Phạm vi và chiến lược kiểm thử

Dự án kiểm thử theo 3 lớp bám sát 9 Use Case (`UC-01`..`UC-09`) và 8 trường hợp biên (`EB-01`..`EB-08`) trong [`AGENTS.md`](../AGENTS.md):

| Lớp kiểm thử | Đối tượng | Công cụ / Cách thực hiện | Trọng tâm |
| --- | --- | --- | --- |
| **1. Kiểm tra tĩnh & Build** | Backend (`backend/app/`) & Frontend (`frontend/app/`) | `python -m compileall`, import OpenAPI schema, `oxlint`, `tsc -b && vite build` (tự động hóa qua [`Makefile`](../Makefile) và [`scripts/build.ps1`](../scripts/build.ps1)) | Phát hiện lỗi cú pháp, lỗi kiểu TypeScript, lỗi đóng gói |
| **2. Kiểm thử API & Nghiệp vụ** | 23 endpoint ở 6 router (`auth`, `wallet`, `stations`, `reservations`, `sessions`, `admin`) & hàm tính phí (`pricing.py`) | `pytest` + `httpx` chạy trên FastAPI và PostgreSQL thật ([`tests/smoke/test_csms_e2e.py`](../tests/smoke/test_csms_e2e.py)) | Xác thực JWT / `X-Guest-Token`, tính cọc/hoàn cọc (100% / 50%), chặn trùng lịch, hoàn tiền khi Admin chuyển `offline` |
| **3. Kiểm thử E2E & Giao diện thủ công** | Luồng liên phân hệ FE + BE trên **bản public** (<https://csms.anhduclee.io.vn> và <https://csms.anhduclee.io.vn/docs>) hoặc cục bộ (`http://localhost:5173` + `http://localhost:8000/docs`) + `ticker` 5 giây | Thực thi theo kịch bản E2E-1..E2E-3 trong [`docs/test-scenario.md`](./test-scenario.md) và kiểm thử trình duyệt | Bản đồ Leaflet, tìm kiếm tiếng Việt không dấu, polling realtime 5s, các kịch bản phụ thuộc đồng hồ thực (`ticker`, no-show) |

---

## 2. Cấu trúc thư mục `tests/` và tài liệu kiểm thử liên quan

```text
tests/
├── README.md                        # Hướng dẫn chạy nhanh bộ test tự động
└── smoke/
    └── test_csms_e2e.py             # Bộ kiểm thử API E2E & unit tính phí (pytest)
```

### Danh mục đầu mục kiểm thử của nhóm

| Hạng mục | Đường dẫn tài liệu | Nội dung chính | Trạng thái |
| --- | --- | --- | --- |
| **Test (Tổng hợp)** | [`docs/test-overview.md`](./test-overview.md), [`tests/README.md`](../tests/README.md) | Chiến lược kiểm thử, phân tầng, hướng dẫn chạy và điều phối | Đã hoàn thành |
| **Test plan** | `docs/test-plan.md` *(chờ nhánh con)* | Kế hoạch, lịch trình, tiêu chí vào/ra, phân công | Đang chờ thành viên phụ trách |
| **Functional test case** | `docs/functional-test-cases.md` *(chờ nhánh con)* | Ca kiểm thử chức năng theo `UC-01`..`UC-09` | Đang chờ thành viên phụ trách |
| **UI test case** | `docs/ui-test-cases.md` *(chờ nhánh con)* | Kiểm thử giao diện `MapPage`, `ProfilePage`, `AdminPage`, `LoginPage`, `RegisterPage` | Đang chờ thành viên phụ trách |
| **Integration test case** | `docs/integration-test-cases.md` *(chờ nhánh con)* | Kiểm thử tích hợp FE ↔ BE ↔ PostgreSQL ↔ Ticker | Đang chờ thành viên phụ trách |
| **Test scenario** | [`docs/test-scenario.md`](./test-scenario.md) | 3 kịch bản E2E liên phân hệ (E2E-1, E2E-2, E2E-3) + bảng tính mẫu | Đã hoàn thành |
| **Test data** | `docs/test-data.md` *(chờ nhánh con)* | Bộ dữ liệu mẫu (trạm, trụ, tài khoản, khung giờ biên) | Đang chờ thành viên phụ trách |
| **Test execution report** | [`docs/test-execution-report.md`](./test-execution-report.md) | Báo cáo kết quả thực thi thực tế (Pass / Fail / Blocked / Warning) | Đã hoàn thành |

---

## 3. Lệnh kiểm tra hiện có

### Kiểm tra build & static check (không cần chạy DB)
Xem chi tiết tại [`docs/build.md`](./build.md):
```bash
# Linux / macOS / WSL
make verify-local

# Hoặc kiểm tra trực tiếp Frontend
cd frontend/app
npm run lint
npm run build
```

### Chạy bộ kiểm thử API E2E & tính phí (`pytest`)
Chi tiết cài đặt và biến môi trường xem tại [`tests/README.md`](../tests/README.md):
```bash
# Tại thư mục backend (đã kích hoạt .venv và có PostgreSQL đang chạy)
DATABASE_URL="postgresql+asyncpg://csms:csms@localhost:5433/csms" \
  .venv/bin/pytest ../tests/smoke/test_csms_e2e.py -v
```
