> Hồ sơ lịch sử của bản trước khi thiết kế lại. Xem [đặc tả hiện hành](README.md) và [kết quả kiểm thử mới](test-report.md).

# Thành viên & Đóng góp — CSMS (Nhóm SE_10)

> Tài liệu này tổng hợp **thành viên nhóm**, **vai trò**, **phân công đầu việc** và **đóng góp
> thực tế** cho dự án CSMS. Số liệu commit được đếm trực tiếp từ lịch sử Git của
> <https://gitlab.com/anhduclee/csms>; phân công đầu việc đối chiếu với cột **F–M** của
> `Checklist.xlsx` (sheet **Checklist**) và mã `docs(#N)` trong thông điệp commit.

---

## 1. Thông tin dự án

| Hạng mục | Giá trị |
| --- | --- |
| **Repository** | <https://gitlab.com/anhduclee/csms> |
| **Bản demo (public)** | <https://csms.anhduclee.io.vn> |
| **Nhánh chính** | `main` |
| **Tổng commit** | **114** — trong đó **68 commit non-merge** và **46 merge commit** |
| **Quy trình** | Làm trực tiếp/nhánh phụ rồi merge vào `main`, **không dùng Pull Request** |
| **Công nghệ** | FastAPI + PostgreSQL (backend), React 19 + TypeScript + Vite (frontend), Docker Compose |

---

## 2. Tài khoản demo

Thông tin đăng nhập **trùng khớp hoàn toàn với [`.env.example`](../.env.example)**:

| Vai trò | Username | Password | Số dư | Nguồn |
| --- | --- | --- | ---: | --- |
| **Admin** | `admin` | `123456` | 5.000.000 ₫ | `ADMIN_USERNAME` / `ADMIN_PASSWORD` |
| **User demo** | `user` | `123456` | 1.000.000 ₫ | `DEMO_USERNAME` / `DEMO_PASSWORD` |
| **User phụ** | `user2` | `123456` | 500.000 ₫ | `seed.py` (dùng chung `DEMO_PASSWORD`) |
| **Khách vãng lai** | — | — | — | Không cần tài khoản, nhận `guest_token` |

> ⚠️ **Lưu ý fallback:** nếu chạy ứng dụng **không có** file `.env`, `backend/app/core/config.py`
> sẽ dùng giá trị mặc định `admin` / **`admin123`** (khác với `123456` trong `.env.example`).
> Trên môi trường đã deploy, tài khoản theo `.env.example` là chuẩn.

---

## 3. Thành viên, vai trò & đóng góp

| Thành viên | Git / GitLab | Vai trò (WBS / Dự án) | Commit (non-merge) | Đóng góp trọng tâm |
| --- | --- | --- | ---: | --- |
| **Lê Anh Đức** | `anhduclee` | **Trưởng nhóm kiêm DevOps** | **18** | Kiến trúc backend, **CI/CD** (`Add CI/CD`, `Fix VPS_HOST`, `Fix DEPLOY_PATH`), **triển khai production** lên `csms.anhduclee.io.vn`, mapping design pattern Spring Boot → FastAPI, sửa lỗi Docker, chuẩn hoá tài liệu deploy. Đầu việc: **4, 12, 20, 28, 36, 44** |
| **Bùi Đức Tuấn** | `Tuanducbu1` | PM / Product Owner — Frontend UI-UX | **13** | Khởi tạo backend & frontend; Product Vision, Class Diagram, UI test case, Traceability Matrix, Sprint 2 completion. Đầu việc: **2, 10, 18, 26, 34, 42** |
| **Đinh Huy Hoàng** | `hoangdh441` | Kiến trúc sư & Backend Lead | **6** | Product Backlog, Sequence Diagram, Integration test case, Design Patterns, Deployment Guide, Tổng hợp nhiệm vụ kỹ thuật. Đầu việc: **3, 11, 19, 27, 35, 43** |
| **Lê Quang Linh** | `Kazu1810` | Business Analyst | **6** | User Stories, Deployment Diagram, Test data, MVC Architecture, Môi trường Deploy, tài liệu UI. Đầu việc: **5, 13, 21, 29, 37, 45** |
| **Nguyễn Chiến Công** | `cn438010` | Database / DBA | **6** | Database design, ERD, prototype & wireframe, seed accounts, tầng data access, báo cáo kiểm thử. Đầu việc: **6, 14, 22, 30, 38, 46** |
| **Nguyễn Thành Nam** | `nguyennamtd06` | Tài liệu & Backend | **6** | UML tổng hợp, Test overview, Test execution report, Strategy pattern, Link demo & tài khoản, tổng hợp tài liệu. Đầu việc: **7, 15, 23, 31, 39, 47** |
| **Nguyễn Quý Lê Minh** | `leminh4.5.2006` | QA Lead / Tester | **5** | Use Case Diagram, Test plan, Bug report, Test summary, User Story & PBI completion report. Đầu việc: **8, 16, 24, 32, 40, 48** |
| **Trần Chí Đạt** | `chidat169` | QA Engineer / Test Automation | **8** | Activity Diagram, Functional test case, Evidence kiểm thử, Increment cuối, Sprint 1 completion. Đầu việc: **9, 17, 25, 33, 41** |
| | | **Tổng cộng** | **68** | |

---

## 4. Phân công đầu việc theo Checklist

Bảng dưới ánh xạ **cột chữ ký** trong `Checklist.xlsx` ↔ **số thứ tự đầu việc** (cột A của sheet Checklist).

| Cột | Thành viên | Đầu việc phụ trách |
| :---: | --- | --- |
| F | Bùi Đức Tuấn | 2, 10, 18, 26, 34, 42 |
| G | Đinh Huy Hoàng | 3, 11, 19, 27, 35, 43 |
| H | Lê Anh Đức | 4, 12, 20, 28, 36, 44 |
| I | Lê Quang Linh | 5, 13, 21, 29, 37, 45 |
| J | Nguyễn Chiến Công | 6, 14, 22, 30, 38, 46 |
| K | Nguyễn Thành Nam | 7, 15, 23, 31, 39, 47 |
| L | Nguyễn Quý Lê Minh | 8, 16, 24, 32, 40, 48 |
| M | Trần Chí Đạt | 9, 17, 25, 33, 41 |

### Đối chiếu với mã `docs(#N)` trong commit

Chạy `git log --no-merges` và trích mã `#N` từ thông điệp commit cho kết quả:

| Thành viên | Mã đầu việc có commit tương ứng |
| --- | --- |
| Bùi Đức Tuấn | 1, 10, 18, 34, 42 |
| Đinh Huy Hoàng | 3, 11, 19, 27, 35, 43 |
| Lê Anh Đức | 4, 12, 20, 28, 36, 44 |
| Lê Quang Linh | 5, 13, 21, 29, 37, 45 |
| Nguyễn Chiến Công | — *(commit không gắn mã `#N`)* |
| Nguyễn Thành Nam | 7, 15, 23, 31, 39, 47 |
| Nguyễn Quý Lê Minh | 8, 16, 24, 40, 48 |
| Trần Chí Đạt | 9, 17, 25, 33, 41 |

> **Ghi chú minh bạch:** hai đầu việc **#2 (Product Vision của Tuấn)** và **#32 (Observer của Minh)**
> chưa có commit gắn mã tương ứng tại thời điểm lập hồ sơ — Product Vision được tạo trong commit khởi tạo `207170f`
> (không ghi mã). Bản hiện hành đã có [Observer sau quyết toán](design-patterns.md#observer-khi-phiên-đã-được-quyết-toán). Nguyễn Chiến Công
> đóng góp bằng các commit `feat(backend)` / `docs(db)` không gắn mã `#N`.

---

## 5. Đóng góp kỹ thuật định lượng

| Hạng mục | Số lượng | Vị trí |
| --- | ---: | --- |
| API endpoint | **30** operation / 26 path | [`backend/app/routers/`](../backend/app/routers/) + `main.py` |
| Router | **6** | `auth`, `wallet`, `stations`, `reservations`, `sessions`, `admin` |
| Module truy vấn (`db/queries/`) | **6** module, **56** hàm | [`backend/app/db/queries/`](../backend/app/db/queries/) |
| Module service | **7** | [`backend/app/services/`](../backend/app/services/) |
| Bảng PostgreSQL | **6** | [`backend/app/models/`](../backend/app/models/) |
| Trường hợp biên (Edge Case) | **8** (`EB-01`..`EB-08`) | [`AGENTS.md`](../AGENTS.md) |
| Use Case | **9** (`UC-01`..`UC-09`) | [`AGENTS.md`](../AGENTS.md) |
| Màn hình UI `.tsx` | **11** (5 page + 6 component) | [`frontend/app/src/`](../frontend/app/src/) |
| File test tự động | **4** file, **24** ca | [`backend/tests/`](../backend/tests/), [`tests/smoke/`](../tests/smoke/) |
| Trạm / trụ seed | **14** trạm / **38** trụ | [`backend/app/seed.py`](../backend/app/seed.py) |

---

## 6. Cách tái lập số liệu trong tài liệu này

```bash
git clone https://gitlab.com/anhduclee/csms.git && cd csms

# Tổng commit
git rev-list --count HEAD                    # 114
git rev-list --no-merges --count HEAD        # 68
git rev-list --merges --count HEAD           # 46

# Commit theo từng thành viên (non-merge)
git shortlog -sne --no-merges HEAD

# Mã đầu việc đã làm theo commit
git log --no-merges --format='%an %s' | grep -o '#[0-9]*'

# Số endpoint
grep -rc '@router\.\(get\|post\|put\|patch\|delete\)' backend/app/routers/ | awk -F: '{s+=$2} END {print s}'
```
