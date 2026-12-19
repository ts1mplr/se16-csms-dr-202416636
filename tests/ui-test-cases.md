# Kiểm tra thủ công trên trình duyệt

| Luồng | Thao tác | Kết quả cần đối chiếu |
|---|---|---|
| UC01 | Tìm địa chỉ không dấu, cho phép rồi từ chối định vị | Danh sách gần nhất hoặc thông báo tìm theo địa chỉ |
| UC01 | Chọn trạm Hồ Tây, chọn điểm xuất phát trên bản đồ gần trung tâm Hà Nội | Hiển thị đường đi A*, khoảng cách theo m hoặc km, danh sách các đường, và cho phép xóa tuyến |
| UC01 | Chọn điểm ngoài mạng đường ô tô, ví dụ giữa Hồ Tây hoặc trong lối đi bộ | Tự chiếu điểm lên đoạn đường ô tô có kết nối; hiển thị tuyến A*, điểm lên/xuống đường và tổng khoảng cách trên đường ô tô |
| UC02–03 | Đăng nhập, chọn trụ, đặt lịch trước 90 phút rồi hủy | Cọc đủ, hoàn đủ, lịch đổi trạng thái và có hai biến động ví |
| UC04–05 | Mở trụ trống khi chưa đăng nhập, đăng nhập và sạc, tải lại rồi dừng | Yêu cầu đăng nhập, khôi phục đúng phiên, một hóa đơn |
| UC06–07 | Tạo ba lệnh nạp, chọn hủy, thất bại và thành công | Chỉ lần cuối tăng số dư, lịch sử có cả ba trạng thái |
| UC08–09 | Dùng admin tạo trụ, cho tài xế sạc, chuyển bảo trì, mở lại | Phiên miễn phí, bảo toàn thưởng, trụ nhận phiên mới sau khi mở |
