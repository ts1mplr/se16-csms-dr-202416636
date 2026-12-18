# Thành viên và đóng góp CSMS

Dự án CSMS của nhóm SE_10 VietCam United dùng GitLab và nhánh chính `main`. Phân công dưới đây ghi nhận vai trò và đầu việc của nhóm. Các mã trong cột đóng góp là mã phân công của nhóm.

| Thành viên | GitLab | Vai trò | Đóng góp |
|---|---|---|---|
| **Lê Anh Đức** | `anhduclee` | **Trưởng nhóm kiêm DevOps** | Kiến trúc backend, **CI/CD** (`Add CI/CD`, `Fix VPS_HOST`, `Fix DEPLOY_PATH`), chuẩn bị triển khai, mô hình hóa các mẫu thiết kế trên FastAPI, sửa lỗi Docker, chuẩn hóa tài liệu triển khai. Đầu việc: **4, 12, 20, 28, 36, 44** |
| **Bùi Đức Tuấn** | `Tuanducbu1` | PM / Product Owner — Frontend UI-UX | Khởi tạo backend và frontend, Product Vision, Class Diagram, UI test case, Traceability Matrix, Sprint 2 completion. Đầu việc: **2, 10, 18, 26, 34, 42** |
| **Đinh Huy Hoàng** | `hoangdh441` | Kiến trúc sư & Backend Lead | Product Backlog, Sequence Diagram, Integration test case, Design Patterns, Deployment Guide, Tổng hợp nhiệm vụ kỹ thuật. Đầu việc: **3, 11, 19, 27, 35, 43** |
| **Lê Quang Linh** | `Kazu1810` | Business Analyst | User Stories, Deployment Diagram, Test data, MVC Architecture, Môi trường Deploy, tài liệu UI. Đầu việc: **5, 13, 21, 29, 37, 45** |
| **Nguyễn Chiến Công** | `cn438010` | Database / DBA | Database design, ERD, prototype & wireframe, seed accounts, tầng data access, báo cáo kiểm thử. Đầu việc: **6, 14, 22, 30, 38, 46** |
| **Nguyễn Thành Nam** | `nguyennamtd06` | Tài liệu & Backend | UML tổng hợp, Test overview, Test execution report, Strategy pattern, Link demo & tài khoản, tổng hợp tài liệu. Đầu việc: **7, 15, 23, 31, 39, 47** |
| **Nguyễn Quý Lê Minh** | `leminh4.5.2006` | QA Lead / Tester | Use Case Diagram, Test plan, Bug report, Test summary, User Story & PBI completion report. Đầu việc: **8, 16, 24, 32, 40, 48** |
| **Trần Chí Đạt** | `chidat169` | QA Engineer / Test Automation | Activity Diagram, Functional test case, Evidence kiểm thử, Increment cuối, Sprint 1 completion. Đầu việc: **9, 17, 25, 33, 41** |

## Đếm công việc theo phiên bản

Chạy từ gốc repo với đúng revision cần báo cáo. Lịch sử Git ghi tác giả commit và các merge request có trong commit message. Khi một người dùng nhiều địa chỉ Git, đối chiếu trước khi gộp số liệu theo thành viên.

~~~sh
git rev-parse --short HEAD
git rev-list --count HEAD
git rev-list --count --no-merges HEAD
git rev-list --count --merges HEAD
git shortlog -sne --no-merges HEAD
git log HEAD --format=%b
~~~

[Xem tổng hợp kỹ thuật](technical-tasks-summary.md) · [Xem gói bàn giao](release.md)
