# Functional Test Cases — CSMS

**Checklist dòng 17. Phạm vi UC-01 đến UC-09.**

## Dữ liệu và cách kiểm thử

- Sử dụng giao diện **<https://csms.anhduclee.io.vn>** (bản public) hoặc Swagger tại <https://csms.anhduclee.io.vn/docs>.
- Khi cần kiểm thử cục bộ: giao diện `http://localhost:5173`, Swagger `http://localhost:8000/docs`.
- Chuẩn bị hai người dùng A và B, một tài khoản Admin và một cửa sổ ẩn danh để thử vai trò khách vãng lai.
- Với các ca tính tiền dưới đây, dùng trụ thử nghiệm có giá 40.000 VND/giờ, chẳng hạn KN-01 nếu dữ liệu mẫu còn nguyên.
- Chạy từng ca với dữ liệu độc lập. Ghi số dư ban đầu và bảo đảm trụ có trạng thái, lịch đặt và phiên sạc như cột Tiền điều kiện.
- Với ca thời gian thực, đối chiếu phí theo thời điểm bắt đầu và kết thúc máy chủ ghi nhận. Kiểm tra mốc đúng 15 hoặc 60 phút bằng đồng hồ có thể kiểm soát.

## Danh sách ca kiểm thử

| Mã ca | UC / EB | Tiền điều kiện | Thao tác | Kết quả mong đợi |
| --- | --- | --- | --- | --- |
| FT-01 | UC-01 | Có tên đăng nhập chưa tồn tại | Đăng ký, sau đó đăng nhập bằng thông tin vừa tạo | Tạo được tài khoản, đăng nhập thành công và thấy số dư ban đầu bằng 0 |
| FT-02 | UC-01 | A đã có tài khoản | Đăng nhập bằng tên của A với mật khẩu sai | Bị từ chối, không mở được phiên đăng nhập |
| FT-03 | UC-01 | A đã đăng nhập, ghi lại số dư | Nạp 100.000 VND | Số dư tăng đúng 100.000 VND |
| FT-04 | UC-01 | A đã đăng nhập, ghi lại số dư | Thử nạp 0 VND | Yêu cầu bị từ chối, số dư giữ nguyên |
| FT-05 | UC-02 | Có trạm Hồ Tây trong dữ liệu mẫu | Tìm `ho tay`, sau đó chọn trạm | Tìm thấy Hồ Tây và xem được địa chỉ, đơn giá và danh sách trụ |
| FT-06 | UC-03 | Trụ trống, A có 100.000 VND | Đặt lịch 1 giờ, bắt đầu sau ít nhất 2 giờ | Lịch ở trạng thái `booked`, cọc 40.000 VND, ví còn 60.000 VND |
| FT-07 | UC-03 | Trụ đã có lịch của A, B có đủ tiền | B đặt cùng trụ và khung giờ giao với lịch A | Lịch của B bị từ chối, ví B giữ nguyên |
| FT-08 | UC-03 | Trụ trống, A có 30.000 VND | A đặt lịch 1 giờ, bắt đầu sau ít nhất 2 giờ | Báo thiếu tiền cọc, không tạo lịch, ví vẫn có 30.000 VND |
| FT-09 | UC-03 | Trụ trống, A đủ tiền | Đặt lịch dài 14 phút, bắt đầu sau ít nhất 2 giờ | Bị từ chối vì dưới thời lượng tối thiểu, ví giữ nguyên |
| FT-10 | UC-04 | A đã đặt lịch, tiền cọc 40.000 VND | Hủy khi còn 65 phút đến giờ bắt đầu | Lịch `closed`, hoàn 40.000 VND vào ví |
| FT-11 | UC-04 | A có lịch khác với tiền cọc 40.000 VND | Hủy khi còn 59 phút đến giờ bắt đầu | Lịch `closed`, hoàn 20.000 VND vào ví |
| FT-12 | UC-05 / EB-01 | Trụ rảnh, còn 14 phút đến lịch kế tiếp | Khách vãng lai chọn bắt đầu sạc | Bị từ chối, không tạo phiên sạc |
| FT-13 | UC-05 / EB-04 | Đã qua 20 phút kể từ khi lịch A bắt đầu, trụ rảnh | B thử sạc trước, sau đó A thử sạc | B bị từ chối, A mở được phiên và trụ chuyển `charging` |
| FT-14 | UC-06 / EB-05 | A đã cọc 40.000 VND cho lịch 1 giờ và bắt đầu đúng giờ | A dừng sau đúng 30 phút | Phí 20.000 VND, hoàn 20.000 VND, phiên `completed`, lịch `closed`, trụ `available` |
| FT-15 | UC-07 / EB-02 | Trụ rảnh, còn 16 phút đến lịch B | Khách bắt đầu sạc và giữ phiên đến giờ lịch B | Khách được mở phiên. Khi ticker xử lý, phiên được chốt tại giờ bắt đầu lịch B. Sau đó B có thể mở phiên |
| FT-16 | EB-03 | A có lịch `booked` và không đến sạc | Chờ qua giờ kết thúc và cho ticker xử lý | Lịch chuyển `closed`, tiền hoàn bằng 0, trụ `available` nếu không có phiên khác |
| FT-17 | UC-08 / EB-06 | A đặt 1 giờ và bắt đầu đúng giờ. Lịch B bắt đầu 15 phút sau giờ kết thúc lịch A | Để A tiếp tục sạc đến giờ lịch B | Phiên tiếp tục qua giờ kết thúc lịch A. Khi đến lịch B, chốt phiên 75 phút, phí 50.000 VND và trừ thêm 10.000 VND ngoài cọc |
| FT-18 | UC-03 / EB-07 | Trụ trống, A và B đều đủ tiền | Gửi đồng thời hai yêu cầu đặt cùng trụ và cùng khung giờ | Chỉ một lịch được tạo. Chỉ ví của người đặt thành công bị trừ cọc |
| FT-19 | UC-09 | A là người dùng thường | Dùng tài khoản A gọi API đổi trạng thái trụ của Admin | Bị từ chối, trạng thái trụ giữ nguyên |
| FT-20 | UC-09 / EB-08 | A đang sạc theo lịch có cọc, B có lịch tương lai trên cùng trụ | Admin chuyển trụ sang `offline` | Phiên A kết thúc với phí 0 VND. A và B được hoàn đủ cọc. Các lịch liên quan đóng, trụ từ chối đặt và sạc mới |