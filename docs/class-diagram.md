# Mô hình miền

## 2.3. Các lớp lĩnh vực

## Sáu lớp miền

Mỗi trạm gồm các trụ có lịch độc lập. Hai đối tượng Reservation và ChargingSession tách quyền giữ chỗ khỏi lần sử dụng thực tế. Một lịch có thể bị hủy mà chưa phát sinh phiên. Một phiên trực tiếp có thể tồn tại khi không có lịch.

![Hình 2.2. Lớp miền và bội số quan hệ trong toàn bộ lịch sử](figures/88.png)

Hình 2.2. Lớp miền và bội số quan hệ trong toàn bộ lịch sử

## Đọc các quan hệ

Mỗi lịch chỉ định một trụ và một tài xế. Mỗi phiên cũng thuộc đúng một tài xế và một trụ. Mối liên hệ giữa lịch và phiên là tùy chọn ở cả hai đầu. Số phiên trong lịch sử có thể lớn hơn một, nhưng tại mỗi thời điểm chỉ một phiên được hoạt động trên từng trụ và từng tài khoản.

Mỗi giao dịch thuộc một tài khoản. Giao dịch nạp tiền không cần lịch hay phiên. Thu cọc và hoàn cọc liên kết với lịch. Thu thêm phí liên kết với phiên. Một giao dịch có thể tham chiếu cả hai khi quyết toán lịch đã sử dụng.

## 2.4. Trách nhiệm và tính tối giản

| Lớp | Trách nhiệm và dữ liệu cần bảo toàn |
|---|---|
| Station | Cung cấp vị trí và giá hiện hành. Khi đổi giá, lịch đã xác nhận vẫn dùng giá tại lúc đặt. Phiên trực tiếp lưu giá tại lúc mở. |
| Charger | Quản lý mã trụ và tình trạng phục vụ. Quyền dùng tại một thời điểm được suy ra từ tình trạng, phiên hoạt động và lịch hiệu lực. |
| Reservation | Lưu chủ lịch, trụ, khoảng giữ chỗ, giá và cọc. Chịu trách nhiệm kiểm tra quyền hủy và xác định khoản hoàn. |
| ChargingSession | Ghi mốc mở, mốc dừng, lý do kết thúc, giá, thời gian miễn phí, thực trả và thưởng mới. Lưu kết quả cuối để trả lại khi yêu cầu lặp. |
| User | Giữ vai trò, số dư ví, thời gian thực trả chưa đủ mốc và thưởng khả dụng. Cập nhật đồng thời với biên nhận khi chốt phiên. |
| Transaction | Ghi từng biến động tiền, loại giao dịch, số tiền, trạng thái, mã tham chiếu và thời điểm. Khoản chờ xác nhận chưa tác động lên ví. |

## Vì sao có thể gộp dữ liệu thưởng?

Mọi thay đổi thưởng đều xuất phát từ phiên đã chốt. Có thể tính lại số phút còn dùng được bằng tổng phút đã cấp trừ tổng phút đã sử dụng trên các phiên hợp lệ. Hai giá trị trên User giúp kiểm tra nhanh khi mở phiên. Chi tiết trên ChargingSession cho phép đối chiếu nếu tổng bị lệch.

RewardAccount và RewardEntry chỉ cần tách riêng nếu sau này xuất hiện nguồn cấp thưởng độc lập, nhiều chương trình có hạn dùng hoặc điều chỉnh thủ công. Trong phạm vi hiện tại, thêm hai lớp này sẽ buộc hệ thống duy trì thêm một lịch sử trùng với biên nhận phiên.

## Vì sao giữ Transaction?

Một lệnh nạp có thể chờ xác nhận trước khi người dùng đặt lịch. Một lịch bị hủy có cả khoản trừ cọc và khoản hoàn dù chưa có phiên. Vì vậy, lưu duy nhất phí trên phiên sẽ làm mất thông tin cần để đối soát ví.

Cổng thanh toán là hệ thống bên ngoài. Bộ điều phối thời gian và bộ xử lý thông báo là thành phần kỹ thuật. Chúng xuất hiện trong sơ đồ kiến trúc ở chương 4.
