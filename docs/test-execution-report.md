# Báo cáo thực thi kiểm thử

Đợt 18/12/2026 chạy trên working tree dựa trên `e257630` với các cập nhật kiến trúc hiện hành. Môi trường là Docker Compose cô lập, PostgreSQL 18, Python 3.12, Node 24 và Chromium qua Playwright 1.55. Bộ ASGI tạo schema riêng và cố định đồng hồ. Gateway và trình duyệt dùng dữ liệu dev của stack thử nghiệm.

| Nhóm | Kết quả quan sát | Điểm cần đối chiếu khi chạy lại |
|---|---|---|
| Backend unit | **18/18 đạt**, mã thoát 0. | Có ba ca Observer cho phát sau commit/hủy đăng ký, commit thất bại và observer lỗi. |
| Frontend unit | **1/1 đạt**, mã thoát 0. | Kiểm tra năm đầu vào giờ đặt, gồm qua nửa đêm. |
| Docker build | **Đạt.** Tạo ba image ứng dụng. | Frontend qua `tsc -b` và Vite, stack khởi động với schema và seed mới. |
| Import, OpenAPI và Alembic | **Đạt**, mã thoát 0. | `app.main` và CLI import được; Nginx phục vụ tài liệu dưới `/api`. OpenAPI có 29 đường dẫn, 33 thao tác. `alembic upgrade head` và `alembic check` đạt trên database thử trống. |
| ASGI và PostgreSQL | **Đạt TC01–17**, mã thoát 0. | Bao phủ ngưỡng trước một giờ, đối chiếu sổ giao dịch với số dư và ghi 9 sự kiện quyết toán không trùng. |
| HTTP gateway | **Đạt**, mã thoát 0. | `cancelled OK`, `failed OK`, `success OK`; gửi lại kết quả không làm tăng số dư lần hai. |
| Chromium | **Đạt**, mã thoát 0. | Khôi phục phiên sau khi tải lại, thấy hóa đơn khi dừng và đối chiếu đúng lệnh nạp 50.000 đồng bị hủy trong Hồ sơ. [Bốn ảnh evidence](evidence/README.md). |

## Bằng chứng từ đầu ra

~~~text
Ran 18 tests
OK
✓ chooses the next half-hour, including across midnight
tests 1 / pass 1
Imports and Nginx/OpenAPI OK: 29 paths, 33 operations
No new upgrade operations detected.
TC01, TC02, TC06: station, login, funding, booking limits
TC03–05, TC07, TC17: concurrency, adjacency, both cancellation rates, ownership
TC08–10: short gap, exact cutoff, overtime, no-show
TC11–14: bonus-only, multiple milestones, duplicate settlement and webhook
TC15–16: incident, full restoration and reopening
Observer OK: 9 committed settlements, no duplicates
cancelled OK
failed OK
success OK
Chromium UI OK
~~~

Chạy lại bằng [lệnh kiểm thử](../tests/README.md) và [checklist hồi quy](../tests/regression-checklist.md). Job [GitLab test-dev](../.gitlab-ci.yml) lưu Git SHA và log unit backend, ASGI, gateway trong artifact `test-results/`. Kết quả trên là từ lần chạy local. Các ca UI thủ công ngoài luồng Chromium, kiểm thử tải, trụ thật và thanh toán ngân hàng không thuộc đợt chạy này.

## Kiểm tra khởi tạo database và tài khoản seed

Lần chạy ngày 19/12/2026 xác nhận Compose khởi động trên volume dev mới và `/api/health` trả HTTP 200. Database chỉ có hai tài khoản được cấu hình qua biến môi trường. Bộ ASGI đã kiểm tra rằng schema thiếu `sessions.processed_at` bị từ chối, seed hai lần không tạo tài khoản trùng và TC01–17 vẫn đạt sau khi chuyển sang tự đăng ký tài xế kiểm thử thứ hai. 18 unit test backend tiếp tục đạt.
