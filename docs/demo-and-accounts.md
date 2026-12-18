# Kịch bản trình diễn

| Môi trường | Giao diện | Truy cập |
|---|---|---|
| Dev trên máy | [Mở CSMS](http://localhost:5173), [OpenAPI](http://localhost:5173/api/docs) | Với `.env.example`, tài xế `user` và `user2`, quản trị viên `admin`, mật khẩu mẫu `123456`. |
| Địa chỉ bản public đã ghi trong repo | [Mở CSMS](https://csms.anhduclee.io.vn), [health](https://csms.anhduclee.io.vn/api/health) | Tạo tài khoản tại [trang đăng ký](https://csms.anhduclee.io.vn/register) khi site đang hoạt động. Tài khoản quản trị do người vận hành cấp. Xem [hồ sơ triển khai](contributions.md). |

Kiểm tra từ môi trường bàn giao ngày 18/12/2026 chưa phân giải được tên miền public. Dùng stack dev ở bảng trên để trình diễn trong lúc chờ xác minh DNS hoặc URL hiện hành.

## Kịch bản trên stack dev

1. Mở hai hồ sơ trình duyệt. Dùng `user` chọn một trụ ở Keangnam và đặt trước ít nhất một giờ, sau đó dùng `user2` thử đặt trùng khung giờ. Chỉ lịch đầu tiên được xác nhận.
2. Dùng `admin` chuyển trụ sang bảo trì. Mở Hồ sơ của `user` và đối chiếu trạng thái lịch, cọc đã trả và số dư.
3. Dùng tài khoản mới tạo ba lệnh nạp, lần lượt chọn hủy, thất bại và thành công tại cổng mô phỏng. Hồ sơ phải hiển thị cả ba, còn số dư chỉ tăng sau lệnh thành công.
4. Với trụ khả dụng, bắt đầu sạc, tải lại trang rồi kết thúc. Kiểm tra biên nhận, ví và log `session_settled` của backend theo mã phiên.

[Dựng môi trường](deployment-guide.md) · [Kiểm tra UI](../tests/ui-test-cases.md)
