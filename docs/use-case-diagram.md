# Tác nhân và chín ca sử dụng

## 3.1.2. Tác nhân và đặc tả ca sử dụng

Tài xế đặt lịch và tài xế đến trực tiếp là hai tình huống của cùng một tác nhân. Quản trị viên quản lý tài nguyên. Cổng thanh toán xác nhận tiền nạp. Bộ định thời thuộc CSMS nên các sự kiện đến hạn được mô tả trong luồng xử lý nội bộ.

![Hình 3.2. Các mục tiêu của tác nhân khi tương tác với CSMS](figures/118.png)

Hình 3.2. Các mục tiêu của tác nhân khi tương tác với CSMS

## Cách xác định ca sử dụng

“Đặt trụ” kết thúc khi tài xế có quyền sử dụng một khung giờ xác định. Thu đủ cọc là điều kiện để đạt kết quả đó. Tương tự, cấp thưởng tự động là một phần của quyết toán. Mục tiêu chủ động của tài xế là xem lại lịch sử và quyền lợi qua UC07.

Đăng nhập là điều kiện chung của các thao tác cá nhân. Thiết kế cho phép xem thông tin công khai trước khi đăng nhập. Dịch vụ luôn lấy danh tính từ phiên xác thực.

## Chọn trạm và quản lý lịch

## UC01. Tìm trạm và xem lịch

| Thành phần | Đặc tả |
|---|---|
| Điều kiện | Tài xế cần chọn trụ phù hợp với lộ trình. |
| Luồng chính | Nhập địa chỉ hoặc cho phép dùng vị trí. Hệ thống trả danh sách trạm. Tài xế chọn trạm, xem giá và lịch từng trụ. Tài xế có thể dùng GPS hoặc chọn điểm xuất phát trên bản đồ để nhận tuyến đường A* và khoảng cách. |
| Ngoại lệ | Nếu thiếu vị trí, chuyển sang tìm theo địa chỉ. Khi không còn trụ rảnh, hiển thị khung giờ sau. |
| Kết quả | Tài xế biết khoảng thời gian có thể chọn. Việc xem lịch chưa giữ chỗ. |

## UC02. Đặt trụ

| Thành phần | Đặc tả |
|---|---|
| Điều kiện | Tài xế đã đăng nhập, chọn trụ đang phục vụ và giờ hợp lệ. |
| Luồng chính | Gửi yêu cầu. CSMS kiểm tra cả lịch tài khoản lẫn lịch trụ, tính cọc và kiểm tra ví. Ghi lịch và trừ cọc trong cùng giao dịch. Trả xác nhận. |
| Ngoại lệ | Nếu trùng lịch, trả khoảng giao nhau. Nếu thiếu cọc, thông báo số tiền còn thiếu. Sau khi nạp, yêu cầu đặt lại phải kiểm tra lịch mới nhất. |
| Kết quả | Có đúng một lịch đã xác nhận và một khoản cọc tương ứng. |

## UC03. Hủy lịch

| Thành phần | Đặc tả |
|---|---|
| Điều kiện | Chủ lịch đã đăng nhập, lịch còn hiệu lực và chưa đến giờ. |
| Luồng chính | Chọn lịch. CSMS hiển thị khoản hoàn dự kiến. Khi tài xế xác nhận, hệ thống kiểm tra lại thời điểm, đóng lịch và ghi tiền hoàn. |
| Ngoại lệ | Nếu đã đến giờ hoặc sai chủ lịch, từ chối. Nếu lịch đã hủy, trả kết quả cũ cho chủ lịch. |
| Kết quả | Khoảng giờ được giải phóng. Ví nhận một khoản hoàn theo BRL06. |

## Sử dụng trụ và nạp ví

## UC04. Bắt đầu sạc

| Thành phần | Đặc tả |
|---|---|
| Điều kiện | Tài xế đã đăng nhập và có mặt tại trụ. |
| Luồng chính | Xác định trụ, kiểm tra phiên đang chạy theo tài khoản và trụ. Xác định lịch hiệu lực và chủ lịch. Tính nguồn chi trả, báo giờ dừng dự kiến rồi mở phiên khi trụ sẵn sàng. |
| Ngoại lệ | Từ chối khi trụ lỗi, bận, do người khác giữ hoặc không còn nguồn chi trả. Nếu mở trụ thất bại, không tính phí. |
| Kết quả | Phiên gắn một tài khoản và một trụ. Chỉ gắn lịch nếu sử dụng quyền đặt trước. |

## UC05. Kết thúc sạc

| Thành phần | Đặc tả |
|---|---|
| Điều kiện | Tài xế đang sở hữu phiên hoạt động. |
| Luồng chính | Chọn dừng. CSMS xác định mốc kết thúc, ghi nhận ngắt điện, trừ phút thưởng, quyết toán cọc và ví, cập nhật tích lũy rồi trả biên nhận. |
| Ngoại lệ | Đến giờ bàn giao hoặc cạn nguồn chi trả cũng kích hoạt quy trình này. Nếu trụ lỗi khi đang sạc, chuyển UC09. Yêu cầu lặp trả biên nhận đã có. |
| Kết quả | Phiên đóng, lịch liên quan kết thúc và trụ được đánh giá lại theo lịch hiện tại. |

## UC06. Nạp ví

| Thành phần | Đặc tả |
|---|---|
| Điều kiện | Tài xế đã đăng nhập, nhập số tiền dương. Cổng thanh toán tham gia xác nhận. |
| Luồng chính | CSMS lập lệnh chờ và đưa tài xế đến trang thanh toán. Cổng gửi kết quả về máy chủ. CSMS xác minh giao dịch, cập nhật ví và hiển thị trạng thái. |
| Ngoại lệ | Nếu kết quả chưa về, giữ trạng thái chờ. Nếu thất bại, không cộng tiền. Thông báo trùng chỉ được ghi nhận một lần. |
| Kết quả | Ví tăng đúng số tiền đã được xác nhận thành công. |

## Tra cứu và vận hành

## UC07. Xem lịch sử và thưởng

| Thành phần | Đặc tả |
|---|---|
| Điều kiện | Tài xế đã đăng nhập. |
| Luồng chính | Chọn khoảng ngày, mở một phiên và xem giá, thời lượng, phút thưởng đã dùng, phí, khoản hoàn và thưởng mới. Đối chiếu với số dư hiện tại. |
| Ngoại lệ | Không có dữ liệu thì trả danh sách trống. Từ chối truy vấn phiên của tài khoản khác. |
| Kết quả | Tài xế kiểm tra được vì sao ví và số phút thay đổi. |

## UC08. Quản lý trạm và trụ

| Thành phần | Đặc tả |
|---|---|
| Điều kiện | Quản trị viên đã xác thực quyền vận hành. |
| Luồng chính | Chọn trạm, cập nhật địa chỉ, giá hoặc danh sách trụ. Kiểm tra mã trụ trong trạm và lưu cấu hình. Khi trụ đã sửa xong, xác nhận mở lại. |
| Ngoại lệ | Từ chối mã trùng và giá không hợp lệ. Nếu trụ hỏng trong lúc phục vụ, thực hiện UC09. |
| Kết quả | Lượt mới sử dụng cấu hình có hiệu lực. Biên nhận cũ vẫn giữ đơn giá gốc. |

## UC09. Xử lý sự cố trụ

| Thành phần | Đặc tả |
|---|---|
| Điều kiện | Quản trị viên xác nhận trụ gặp sự cố. |
| Luồng chính | Khóa trụ, xác định phiên đang chạy và các lịch bị ảnh hưởng. Miễn phí phiên, khôi phục thưởng, hoàn cọc từng lịch, ghi lý do và thông báo kết quả. |
| Ngoại lệ | Nếu phiên gắn với một lịch đã hoàn, bỏ qua khoản hoàn trùng. Nếu xử lý bị gián đoạn, tiếp tục các mục chưa hoàn tất. |
| Kết quả | Trụ ngừng phục vụ cho tới khi được mở lại. Mỗi khoản cọc được hoàn đúng một lần. |
