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

## Kiểm thử hồi quy

| Ca | Thao tác | Kết quả |
|---|---|---|
| TC-H03 | Chọn trạm khi chưa đăng nhập, đăng nhập, bắt đầu sạc, tải lại, mở xác nhận dừng rồi Escape, mở lại và xác nhận. | Vẫn ở đúng trạm, hiện mốc dừng, không kết thúc khi hủy xác nhận, biên nhận đủ trường. |
| TC-H04 | Mở hộp nạp, nhập 200.000.000, thử lại với số hợp lệ và hủy tại gateway. | Báo giới hạn tiếng Việt; khi hủy, lịch sử ghi đúng trạng thái. |
| TC-H05 | Lọc Từ ngày trong tương lai, xóa lọc và mở chi tiết phiên. | Không có kết quả khi không khớp, dữ liệu trở lại, xem đúng biên nhận và đóng bằng Escape. |
| TC-H07 | Thu nhỏ viewport 375 px, mở hộp đặt lịch, tạo lịch rồi hủy qua tài khoản. Admin nhập dữ liệu sai và báo sự cố với phiên đang sạc, sau đó mở lại. | Số dư còn thấy, trang không cuộn ngang ngoài bảng, hoàn đủ cọc, lỗi tiếng Việt, biên nhận sự cố và mở được phiên mới. |
| TC-H08 | Mô phỏng lỗi mạng khi đang tìm trạm, chờ hơn 6 giây rồi đóng thông báo. | Thông báo tiếng Việt còn hiện cho tới khi người dùng đóng; tìm lại hoạt động sau khi phục hồi kết nối. |

Các luồng trên nằm trong [smoke Playwright](smoke/browser_ui.py). Kiểm tra dữ liệu biên và tranh chấp nhiều người dùng qua ASGI.
