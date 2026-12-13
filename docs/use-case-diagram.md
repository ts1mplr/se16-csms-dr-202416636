# Use Case Diagram — Hệ thống quản lý trạm sạc xe điện CSMS

Ba sơ đồ dưới đây mô tả cách khách vãng lai, người dùng, quản trị viên và tác vụ nền Ticker tương tác với các chức năng của CSMS (dòng 8 checklist). Các mã UC-01 đến UC-09 bám theo [đặc tả nghiệp vụ](../AGENTS.md), trong đó một số use case được tách thành các thao tác nhỏ để thể hiện rõ quyền của từng tác nhân.

**Cách đọc sơ đồ**

- Đường liền nối tác nhân với chức năng mà họ tham gia. Khung chữ nhật xác định phạm vi hệ thống đang xét.
- Mũi tên nét đứt **«include»** đi từ chức năng chính đến hành vi bắt buộc trong luồng thành công.
- Mũi tên nét đứt **«extend»** đi từ hành vi bổ sung về chức năng gốc. Các số [1]–[6] dẫn tới điều kiện kích hoạt dưới từng hình. Khi điều kiện thỏa mãn, hệ thống thực hiện quy tắc tương ứng.
- Vị trí các hình elip không biểu thị thứ tự thực hiện. Các hành vi được tách ra để giải thích quan hệ vẫn thuộc phạm vi 9 use case của dự án.

## 1. Tài khoản và tra cứu trạm

![Khách đăng ký và tra cứu trạm, người dùng đăng nhập và nạp tiền, quản trị viên đăng nhập](./uc1.svg)

| Mã | Tác nhân | Chức năng |
| --- | --- | --- |
| UC-01 | Khách vãng lai, người dùng, quản trị viên | Khách tạo tài khoản. Người dùng và quản trị viên đăng nhập bằng tài khoản tương ứng. Người dùng đã đăng nhập có thể nạp một số tiền dương vào ví giả lập. |
| UC-02 | Khách vãng lai, người dùng | Mở bản đồ, tìm trạm theo địa chỉ và xem đơn giá, trạng thái trụ cùng lịch đặt. Người dùng có thể tìm địa chỉ bằng tiếng Việt không dấu. |

### Quan hệ trong sơ đồ 1

| Quan hệ và chiều mũi tên | Điểm áp dụng |
| --- | --- |
| Đăng nhập → «include» → Xác thực tài khoản | Hệ thống kiểm tra thông tin đăng nhập trước khi cấp token cho người dùng hoặc quản trị viên. |
| [1] Tìm trạm theo địa chỉ → «extend» → Xem bản đồ trạm sạc | Trong lúc xem bản đồ, người dùng nhập từ khóa. Giao diện lọc danh sách trạm theo địa chỉ. |
| [2] Xem chi tiết trạm → «extend» → Xem bản đồ trạm sạc | Khi người dùng chọn một trạm, giao diện tải thông tin trụ, đơn giá và lịch đặt. Người dùng có thể chọn trực tiếp trên bản đồ mà không cần tìm kiếm trước. |

Với thao tác nạp tiền và đặt chỗ, phiên đăng nhập hợp lệ là **tiền điều kiện**. Người dùng có thể dùng cùng một phiên để thực hiện nhiều thao tác. Việc đăng nhập vì thế được biểu diễn như một mục tiêu riêng.

[Chỉnh sửa sơ đồ 1 bằng draw.io](./uc1.drawio) · [API tài khoản](../backend/app/routers/auth.py) · [Bản đồ](../frontend/app/src/pages/MapPage.tsx)

## 2. Đặt chỗ và sử dụng trụ sạc

![Người dùng đặt và hủy lịch, khách và người dùng có thể bắt đầu và dừng phiên sạc](./uc2.svg)

| Mã | Tác nhân | Điều kiện và kết quả |
| --- | --- | --- |
| UC-03 | Người dùng | Chọn trụ và khung giờ từ 15 phút đến 24 giờ, đặt trước ít nhất một giờ. Hệ thống kiểm tra trạng thái trụ, lịch trùng và số dư trước khi trừ cọc. |
| UC-04 | Người dùng | Chủ lịch hủy trước giờ bắt đầu. Ví nhận lại 100% cọc nếu còn ít nhất một giờ hoặc 50% nếu còn dưới một giờ. |
| UC-05 | Người dùng, khách vãng lai | Trụ phải hoạt động và còn trống. Trong giờ giữ chỗ, chỉ chủ lịch được bắt đầu sạc. Khách cần còn ít nhất 15 phút trước lượt đặt kế tiếp nếu có. |
| UC-06 | Người dùng, khách vãng lai | Chủ phiên chủ động dừng sạc. Khách xác nhận bằng token của phiên. Hệ thống tính phí theo thời lượng thực tế, ghi nhận thanh toán và đối soát tiền cọc nếu có. |
| UC-08 | Người dùng có lịch đặt | Nếu phiên vẫn đang chạy khi hết giờ đặt và chưa đến lượt của người khác, người dùng có thể tiếp tục sạc trong giới hạn phiên. Hệ thống thu phần phí vượt cọc khi kết thúc. |

### Quan hệ trong sơ đồ 2

| Quan hệ và chiều mũi tên | Điểm áp dụng |
| --- | --- |
| Đặt trước trụ sạc → «include» → Kiểm tra khung giờ và tình trạng trụ | Trước khi nhận lịch, hệ thống kiểm tra thời lượng, thời điểm bắt đầu, trạng thái bảo trì và khả năng trùng lịch. |
| Đặt trước trụ sạc → «include» → Tính và trừ tiền cọc | Hệ thống tính cọc theo thời lượng và đơn giá, kiểm tra số dư rồi trừ cọc nếu ví đủ tiền. Thiếu tiền sẽ kết thúc yêu cầu với thông báo lỗi. |
| Hủy lịch đặt → «include» → Hoàn cọc theo giờ hủy | Hủy hợp lệ luôn có bước hoàn cọc. Mốc một giờ quyết định tỷ lệ 100% hoặc 50% trong cùng bước này. |
| Bắt đầu phiên sạc → «include» → Kiểm tra quyền sử dụng trụ | Hệ thống kiểm tra trụ và quyền giữ chỗ. Khi trụ trống, điều kiện nhận khách và điều kiện số dư của người dùng được xét theo từng đối tượng. |
| Dừng sạc và thanh toán → «include» → Tính phí phiên sạc | Khi chủ phiên dừng sạc, hệ thống tính phí từ thời lượng thực tế và đơn giá trước khi ghi nhận thanh toán. |
| [3] Hoàn phần cọc dư → «extend» → Dừng sạc và thanh toán | Tại bước đối soát, phiên có lịch đặt kết thúc trước giờ hết lịch và phí thực tế thấp hơn cọc. Ví nhận phần chênh lệch. |
| [4] Thu phần phí vượt cọc → «extend» → Dừng sạc và thanh toán | Tại bước đối soát, phiên gắn với lịch đặt kết thúc từ mốc hết lịch trở đi và phí thực tế lớn hơn cọc. Ví bị trừ phần vượt cọc. |

**Phân biệt UC-08 với [4].** UC-08 mô tả việc tiếp tục sạc sau khi hết khung giờ đã đặt. Quan hệ [4] chỉ phát sinh khi quyết toán có khoản phải thu thêm. Ví dụ, người đặt một giờ đến muộn 20 phút và sạc đến 10 phút sau giờ hết lịch thì tổng thời gian sạc là 50 phút. Với cùng đơn giá, phiên này có UC-08 nhưng chưa phát sinh phí vượt cọc.

**Liên hệ giữa UC-08 và UC-07.** A đặt trụ từ 08:00 đến 09:00, B đặt từ 09:15. Nếu A bắt đầu sạc lúc 08:00 và tiếp tục sau 09:00, UC-08 áp dụng cho phần vượt giờ. Đến 09:15, UC-07 ở sơ đồ 3 kết thúc phiên của A để B sử dụng trụ.

[Chỉnh sửa sơ đồ 2 bằng draw.io](./uc2.drawio) · [Đặt và hủy lịch](../backend/app/services/reservation_service.py) · [Xử lý phiên sạc](../backend/app/services/session_service.py)

## 3. Quản trị và xử lý tự động

![Quản trị viên quản lý trụ và xem lịch sử, Ticker kích hoạt xử lý các mốc thời gian](./uc3.svg)

Sơ đồ này lấy **dịch vụ nghiệp vụ CSMS** làm ranh giới. Ticker là tác vụ nền thuộc backend, đóng vai trò tác nhân kích hoạt các xử lý định kỳ trong phạm vi này. Hai tác vụ bổ sung về thời lượng phiên và lịch vắng mặt sử dụng tên quy tắc hoặc mã trường hợp biên theo tài liệu của nhóm.

| Mã hoặc quy tắc | Tác nhân | Điều kiện và kết quả |
| --- | --- | --- |
| UC-07 | Ticker | Khi đến giờ đặt của người khác, hệ thống chốt phí phiên trước tại mốc bắt đầu lịch kế tiếp và nhường trụ cho chủ lịch. |
| Giới hạn phiên | Ticker | Phiên đạt hai giờ được kết thúc tại mốc bắt đầu cộng hai giờ theo quy tắc trong [README](../README.md). |
| EB-03 | Ticker | Khi hết giờ đặt mà chủ lịch vắng mặt và chưa hủy, hệ thống đóng lịch và giữ toàn bộ tiền cọc. |
| UC-09 | Quản trị viên | Quản lý trạm và trụ, xem thống kê và lịch sử giao dịch. Khi chuyển trụ sang bảo trì, hệ thống ngắt phiên, miễn phí phiên bị ngắt và hoàn đủ cọc cho các lịch bị ảnh hưởng trong cùng một giao dịch cơ sở dữ liệu. |

### Quan hệ trong sơ đồ 3

| Quan hệ và chiều mũi tên | Điểm áp dụng |
| --- | --- |
| Ngắt phiên để nhường trụ → «include» → Quyết toán phiên sạc | Khi lịch mới của người khác bắt đầu, hệ thống dùng mốc đó để kết thúc phiên trước, đối soát và ghi giao dịch. |
| Ngắt phiên sau hai giờ → «include» → Quyết toán phiên sạc | Khi đạt giới hạn thời lượng, hệ thống dùng thời điểm bắt đầu cộng hai giờ để quyết toán. Cả hai luồng ngắt tự động đều gọi `settle_session`. |
| [5] Ngắt phiên và miễn phí sạc → «extend» → Đưa trụ vào bảo trì | Trong lúc chuyển trạng thái, nếu còn phiên đang sạc, hệ thống dừng phiên với `free_of_charge=True` và hoàn tiền cọc gắn với phiên nếu có. |
| [6] Đóng lịch và hoàn đủ cọc → «extend» → Đưa trụ vào bảo trì | Sau khi xử lý phiên đang chạy, nếu còn lịch ở trạng thái `booked`, hệ thống đóng từng lịch và hoàn 100% cọc cho chủ lịch tương ứng. |

Hai điều kiện [5] và [6] có thể cùng đúng. Ví dụ, khi trụ có một khách đang sạc và hai lịch đặt sắp tới, hệ thống miễn phí phiên khách và hoàn đủ cọc cho cả hai lịch trong cùng giao dịch. Nếu trụ đang rảnh và không có lịch, quản trị viên vẫn đưa được trụ vào bảo trì.

Luồng UC-07 và luồng dừng chủ động UC-06 có tác nhân khởi phát riêng. Cả hai cùng sử dụng [hàm quyết toán](../backend/app/services/session_service.py). Riêng EB-03 xử lý lịch vắng mặt khi không có phiên sạc tương ứng, nên tác vụ này được nối trực tiếp với Ticker.

[Chỉnh sửa sơ đồ 3 bằng draw.io](./uc3.drawio) · [API quản trị](../backend/app/routers/admin.py) · [Ticker](../backend/app/services/ticker.py) · [Xử lý bảo trì](../backend/app/services/charger_service.py)
