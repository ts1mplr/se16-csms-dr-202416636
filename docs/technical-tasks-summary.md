# Tổng hợp nhiệm vụ kỹ thuật

| Đầu việc | Sản phẩm | Bằng chứng |
|---|---|---|
| Xây dựng backend API | OpenAPI hiện có 29 đường dẫn và 33 thao tác, gồm 32 thao tác nghiệp vụ và một kiểm tra health. | [Router](../backend/app/routers), [điểm vào FastAPI](../backend/app/main.py), [hợp đồng API](api-reference.md). |
| Xây dựng giao diện | 5 trang React cho bản đồ, đăng nhập, đăng ký, hồ sơ và quản trị. | [Routes](../frontend/app/src/App.tsx), [nguyên mẫu](wireframes/index.html), [ca UI](../tests/ui-test-cases.md). |
| Thiết kế cơ sở dữ liệu | 6 bảng nghiệp vụ, ràng buộc lịch chồng lấn và phiên đang sạc duy nhất. | [ERD](database-erd.md), [DDL](../backend/db/init.sql), [migration](../backend/alembic/versions/0001_initial_schema.py). |
| Viết tài liệu | Đặc tả, UML, truy vết, hai sprint, hướng dẫn build/deploy và gói bàn giao. | [Danh mục](README.md), [Release](release.md). |
| Kiểm thử | Unit backend/frontend, ASGI, HTTP qua gateway và trình duyệt. | [Lệnh chạy](../tests/README.md), [báo cáo thực thi](test-execution-report.md), [hồi quy](../tests/regression-checklist.md). |

[Phân công và cách đếm commit/MR theo lịch sử Git](contributions.md)
