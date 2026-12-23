# Yêu cầu giao diện

## 4.5. Thiết kế giao diện

Giao diện ưu tiên thông tin quyết định quyền sử dụng trụ.

## Phản hồi khi điều kiện thay đổi

Nếu một người khác vừa mở phiên, ứng dụng báo trụ đang bận và làm mới danh sách. Khi hết cả tiền lẫn thưởng, ứng dụng gợi ý nạp ví. Nếu còn phút thưởng, nút bắt đầu vẫn khả dụng dù ví bằng 0.

Ở màn hình đặt trước, tài xế thấy riêng số tiền cần cọc và số phút thưởng đang có. Màn hình hủy hiển thị giờ hẹn, thời điểm xác nhận và số tiền hoàn. Khi khoản nạp đang chờ, giao diện hiển thị mã lệnh để người dùng kiểm tra lại.

Trên màn hình quản trị, người vận hành chọn trụ và xem phiên cùng các lịch sẽ bị ảnh hưởng trước khi xác nhận ngừng phục vụ. Sau xử lý, giao diện cho biết khoản nào đã hoàn và khoản nào cần đối chiếu.

## Bản đồ và tuyến đường hiện tại

Trang bản đồ dùng Leaflet và lớp nền OpenStreetMap. Sau khi chọn trạm, tài xế chọn điểm xuất phát trên bản đồ hoặc dùng vị trí thiết bị; giao diện gọi API tuyến đường và vẽ đường ô tô màu xanh cùng các đoạn tiếp cận nét đứt. Danh sách tên đường và khoảng cách chỉ tính phần đường ô tô; giao diện cho phép xóa tuyến. Khi định vị hoặc tìm đường thất bại, thông báo lỗi được hiển thị. Xem [hợp đồng API](api-reference.md#tuyến-đường-đến-trạm) và [ca UI](../tests/ui-test-cases.md).

## Hồi đáp các tình huống sử dụng

- Khi xem trạm đã đăng nhập, chỉ chủ lịch hiệu lực thấy nút bắt đầu sạc trên trụ đang giữ riêng. Lịch dự kiến gợi ý khung đặt tối thiểu 15 phút và được máy chủ kiểm tra lại khi xác nhận.
- Khi mở hoặc khôi phục phiên, giao diện dùng deadline và deadline_reason từ API. Tài xế xác nhận trước khi kết thúc. Biên nhận dùng chung cho bản đồ và trang hồ sơ, hiện thời lượng, đơn giá đã lưu, cọc, phí, thu thêm, khoản hoàn và thưởng.
- Hồ sơ lọc ba bảng lịch sử theo ngày bắt đầu hoặc ngày giao dịch trong múi giờ thiết bị. Có thể mở chi tiết phiên bằng mã phiên hoặc nút Chi tiết.
- Lỗi dữ liệu hiển thị tiếng Việt. Hộp thoại dùng thẻ dialog với nhãn, phím Escape và quản lý focus của trình duyệt. Số dư hiển thị ở thanh điều hướng cả trên điện thoại.
