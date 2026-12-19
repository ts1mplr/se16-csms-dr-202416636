# Báo cáo thực thi kiểm thử

## Kiểm tra mã hiện tại ngày 19/12/2026

Build image backend và frontend bằng Docker; chạy unit backend trong container mới: **24/24 đạt**. Build frontend chạy lại không dùng cache của giai đoạn build: **3/3 unit đạt**, TypeScript và Vite build thành công. Các unit bao gồm định tuyến A* và hiển thị các đoạn đường.

Chạy lại bộ ASGI trên PostgreSQL 18 với schema riêng sau khi khởi tạo database: **thành công**, bao phủ TC01–17 theo bộ tự động, kiểm tra schema và seed, ghi nhận 9 sự kiện quyết toán không trùng. Lần thử trước khi khởi tạo database thất bại do thiếu extension `btree_gist`; lệnh khởi tạo tạo extension cần thiết trước khi chạy lại. Bộ gateway HTTP qua stack Compose đạt cả ba trạng thái `cancelled`, `failed`, `success` và kiểm tra gửi lại. [Bằng chứng và lệnh](evidence/test-run.md).

Smoke Playwright với Microsoft Edge trên stack dev: **đạt**. Đã kiểm tra hiển thị và xóa tuyến từ vị trí giả lập, đăng nhập, sạc, tải lại phiên, dừng và xem biên nhận, hủy nạp và xem lịch sử, từ chối quyền quản trị của tài xế và mở trang quản trị bằng tài khoản admin. [Ảnh và phạm vi](evidence/README.md). Các ca UI khác không nằm trong bộ tự động này; người dùng cho biết đã kiểm tra thủ công các chức năng và thấy hoạt động đúng.
