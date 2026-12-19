# Yêu cầu giao diện

## 4.5. Thiết kế giao diện

Giao diện ưu tiên thông tin quyết định quyền sử dụng trụ.

## Phản hồi khi điều kiện thay đổi

Nếu một người khác vừa mở phiên, ứng dụng báo trụ đang bận và làm mới danh sách. Khi hết cả tiền lẫn thưởng, ứng dụng gợi ý nạp ví. Nếu còn phút thưởng, nút bắt đầu vẫn khả dụng dù ví bằng 0.

Ở màn hình đặt trước, tài xế thấy riêng số tiền cần cọc và số phút thưởng đang có. Màn hình hủy hiển thị giờ hẹn, thời điểm xác nhận và số tiền hoàn. Khi khoản nạp đang chờ, giao diện hiển thị mã lệnh để người dùng kiểm tra lại.

Trên màn hình quản trị, người vận hành chọn trụ và xem phiên cùng các lịch sẽ bị ảnh hưởng trước khi xác nhận ngừng phục vụ. Sau xử lý, giao diện cho biết khoản nào đã hoàn và khoản nào cần đối chiếu.

## Bản đồ và tuyến đường hiện tại

Trang bản đồ dùng Leaflet và lớp nền OpenStreetMap. Sau khi chọn trạm, tài xế chọn điểm xuất phát trên bản đồ hoặc dùng vị trí thiết bị; giao diện gọi API tuyến đường và vẽ đường ô tô màu xanh cùng các đoạn tiếp cận nét đứt. Danh sách tên đường và khoảng cách chỉ tính phần đường ô tô; giao diện cho phép xóa tuyến. Khi định vị hoặc tìm đường thất bại, thông báo lỗi được hiển thị. Xem [hợp đồng API](api-reference.md#tuyến-đường-đến-trạm) và [ca UI](../tests/ui-test-cases.md).
