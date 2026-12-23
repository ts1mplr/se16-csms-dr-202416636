# Báo cáo thực thi kiểm thử

## Kiểm tra ngày 19/12/2026

Build image backend và frontend bằng Docker; chạy unit backend trong container mới: **24/24 đạt**. Build frontend chạy lại không dùng cache của giai đoạn build: **3/3 unit đạt**, TypeScript và Vite build thành công. Các unit bao gồm định tuyến A* và hiển thị các đoạn đường.

Chạy lại bộ ASGI trên PostgreSQL 18 với schema riêng sau khi khởi tạo database: **thành công**, bao phủ TC01–17 theo bộ tự động, kiểm tra schema và seed, ghi nhận 9 sự kiện quyết toán không trùng. Lần thử trước khi khởi tạo database thất bại do thiếu extension `btree_gist`; lệnh khởi tạo tạo extension cần thiết trước khi chạy lại. Bộ gateway HTTP qua stack Compose đạt cả ba trạng thái `cancelled`, `failed`, `success` và kiểm tra gửi lại. Các bằng chứng thực thi được cập nhật theo đợt hồi quy mới ở mục bên dưới.

Smoke Playwright với Microsoft Edge trên stack dev: **đạt**. Đã kiểm tra hiển thị và xóa tuyến từ vị trí giả lập, đăng nhập, sạc, tải lại phiên, dừng và xem biên nhận, hủy nạp và xem lịch sử, từ chối quyền quản trị của tài xế và mở trang quản trị bằng tài khoản admin. Ảnh giao diện của lần kiểm thử hiện hành xem ở mục bên dưới. Các ca UI khác không nằm trong bộ tự động này; người dùng cho biết đã kiểm tra thủ công các chức năng và thấy hoạt động đúng.

## Kiểm tra ngày 23/12/2026

Môi trường Windows, Docker Desktop 29.10.1, PostgreSQL 18, Microsoft Edge và Playwright. Kiểm thử trên working tree tại thời điểm chạy (HEAD là `2f99335`, có thay đổi chưa commit).

| Bộ kiểm tra | Kết quả thực tế |
|---|---|
| Compose build từ mã nguồn, config dev/production và health qua Nginx | Đạt. 4 dịch vụ chạy, DB healthy. |
| Backend unit | 24/24 đạt. |
| Frontend unit và build | 4/4 đạt, TypeScript/Vite thành công. |
| ASGI PostgreSQL | Đạt TC01–17 theo bộ tự động và TC-H01–04, TC-H06. Kiểm tra thêm sai chủ, dữ liệu biên, cập nhật mã trụ đồng thời, lưu giá lịch; 10 sự kiện quyết toán không trùng. |
| Gateway HTTP | Đạt ba trạng thái, gửi lặp và URL bị chỉnh sửa trả HTML 403. |
| Smoke Edge | Đạt tuyến A* từ GPS mô phỏng, lỗi mạng và đóng thông báo; giữ trạm khi đăng nhập, tải lại phiên, thời hạn dừng, xác nhận, hóa đơn, lịch sử/lọc ngày, nạp hủy, đặt và hủy lịch trên 375 px, nhập sai dữ liệu admin, báo sự cố khi đang sạc và mở lại. |
| Đối chiếu schema | Alembic upgrade head và init.sql trên hai database thử độc lập tạo cùng sáu bảng nghiệp vụ với các cột, PK, FK, unique, checks, indexes đã kiểm tra khớp nhau. |

Các ca sử dụng dữ liệu dev, không xóa volume hiện có. Test giao diện và gateway tạo lịch sử thử nghiệm. Xem [lệnh và đầu ra](evidence/test-run.md), [ảnh](evidence/README.md) và [checklist hồi quy](../tests/regression-checklist.md).

Phạm vi còn cần kiểm tra độc lập khi bàn giao gồm tuyến đường thủ công ngoài các ca tự động, trình duyệt/thiết bị khác, kiểm thử tải dài hạn và triển khai VPS thực tế. Slide và video demo trong checklist là tài liệu bên ngoài repo, chưa xác minh nội dung trong đợt này.
