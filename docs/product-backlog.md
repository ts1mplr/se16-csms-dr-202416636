# Mục tiêu, quy tắc và yêu cầu

## 3.1. Yêu cầu chức năng

## 3.1.1. Tổng quan và phân rã chức năng

![Hình 3.1. Các gói chức năng và quan hệ phụ thuộc](figures/103.png)

Hình 3.1. Các gói chức năng và quan hệ phụ thuộc

Gói đặt lịch tra cứu tình trạng trụ và phiên hiện hành. Khi có sự cố, gói vận hành yêu cầu ví hoàn cọc. Khi đóng phiên, gói phiên sạc cập nhật tiền và thưởng. Các mũi tên biểu diễn quan hệ sử dụng giữa các gói.

## Mục tiêu và quy tắc nghiệp vụ

| Mã | Mục tiêu | Dấu hiệu đạt yêu cầu |
|---|---|---|
| BR01 | Giúp tài xế chọn trạm phù hợp. | Tài xế biết vị trí, giá và khoảng trống của từng trụ trước khi đến. |
| BR02 | Bảo đảm quyền giữ chỗ và khai thác thời gian trống. | Không phát sinh hai quyền sử dụng xung đột. Phiên trước kết thúc đúng mốc bàn giao. |
| BR03 | Cho phép đối soát chi phí. | Tài xế giải thích được biến động ví từ tiền nạp, tiền cọc, thời gian sạc và ưu đãi. |
| BR04 | Khuyến khích sử dụng thường xuyên. | Tài xế kiểm tra được phút đã tích, đã dùng và còn lại. |
| BR05 | Bảo vệ quyền lợi khi trụ hỏng. | Trụ lỗi ngừng nhận khách. Tài xế lấy lại tiền và phút thưởng thuộc phiên bị ảnh hưởng. |

## Quy tắc xác định quyền sử dụng

Khoảng thời gian [a, b) gồm thời điểm a và kết thúc ngay trước b. Hai khoảng giao nhau khi thời điểm bắt đầu muộn hơn vẫn sớm hơn thời điểm kết thúc sớm hơn. Vì vậy lịch 14:00–15:00 và 15:00–16:00 có thể nối tiếp.

| Mã | Quy tắc |
|---|---|
| BRL01 | Mọi phiên đều gắn với tài xế đã đăng nhập. Khách vãng lai là tài xế sạc trực tiếp. Một tài khoản và một trụ đều chỉ có tối đa một phiên đang hoạt động. |
| BRL02 | Từ chối lịch giao nhau nếu cùng trụ hoặc cùng tài khoản. Lịch đã hủy hay đã đóng không giữ chỗ. Với các yêu cầu đồng thời, kiểm tra và ghi lịch trong cùng giao dịch. |
| BRL03 | Trong giờ giữ chỗ, chỉ chủ lịch có quyền mở phiên. Ngoài giờ giữ chỗ, tài xế được sạc ngay khi trụ hoạt động, rảnh và còn khả năng thanh toán. Không yêu cầu còn tối thiểu 15 phút. |
| BRL04 | Khi bắt đầu lượt đặt kế tiếp trên trụ, chốt phiên trước tại đúng giờ hẹn. Nếu tài xế còn phiên ở trụ khác, họ phải kết thúc phiên đó trước khi mở phiên mới. |

## Cọc, thanh toán và thưởng

| Mã | Quy tắc |
|---|---|
| BRL05 | Thu đủ giá trị khung giờ từ ví trước khi xác nhận lịch. Phút thưởng không giảm cọc. Nếu thiếu tiền hoặc không tạo được lịch, không trừ cọc. |
| BRL06 | Chỉ chủ lịch được hủy trước giờ bắt đầu. Hoàn đủ nếu còn ít nhất 60 phút, hoàn một nửa nếu còn dưới 60 phút. Vắng mặt cả khung giờ thì mất cọc. |
| BRL07 | Không giới hạn phiên ở hai giờ. Hết giờ đặt, tiếp tục cùng phiên nếu chưa đến lượt kế tiếp và còn nguồn chi trả. Dừng theo yêu cầu, khi hết nguồn chi trả, khi bàn giao hoặc khi trụ gặp sự cố. |
| BRL08 | Dùng thời gian thưởng có sẵn trước, tính phí thời gian còn lại theo giá giờ. Cấn trừ tiền cọc một lần. Hoàn dư hoặc trừ phần thiếu từ ví. Với sạc trực tiếp, tiền cọc bằng 0. |
| BRL09 | Ví 0 đồng vẫn được sạc bằng phút thưởng. Cứ đủ 300 phút thực trả thì tự động cấp 60 phút thưởng cho phiên sau. Giữ phần dư, cho phép nhiều mốc và loại thời gian miễn phí khỏi tích lũy. |
| BRL10 | Cổng ngoài chỉ nạp ví. Mỗi giao dịch nạp thành công được ghi có một lần. Khoản đang chờ hoặc thất bại chưa làm tăng số dư. |
| BRL11 | Khi trụ hỏng, phiên bị ngắt được miễn toàn bộ phí, hoàn đủ cọc và bảo toàn phút thưởng cùng tiến độ tích lũy trước phiên. Hủy các lịch còn hiệu lực bị ảnh hưởng, trả đủ cọc và khóa trụ đến khi quản trị viên mở lại. |

## Các mốc thời gian khác nhau

Thiết kế kế thừa điều kiện đặt trước ít nhất một giờ, thời lượng đặt từ 15 phút đến 24 giờ và chính sách hủy ở BRL06 từ đặc tả đặt lịch của nhóm. Giới hạn 15 phút ở đây áp dụng cho độ dài lịch được tạo. Một phiên sạc trực tiếp vẫn có thể chỉ kéo dài vài phút.

Thời điểm hết lịch kết thúc quyền ưu tiên. Thời điểm kết thúc phiên xác định phí. Nếu không có lượt sau, tài xế đặt đến 15:00 vẫn có thể sạc đến 15:20. Nếu lượt sau bắt đầu lúc 15:10 thì thời lượng tính phí dừng tại 15:10.

## Yêu cầu chức năng và chất lượng

| Mã | Chức năng | Đầu ra có thể kiểm tra |
|---|---|---|
| FR01 | Tìm trạm theo vị trí hoặc địa chỉ và xem lịch. | Trạm, giá giờ, trạng thái và khung giờ từng trụ. |
| FR02 | Xác thực tài khoản và kiểm tra quyền. | Danh tính, vai trò và quyền trên tài nguyên cụ thể. |
| FR03 | Tạo hoặc hủy lịch. | Mã lịch, khung giờ, số cọc và khoản hoàn. |
| FR04 | Mở và theo dõi phiên. | Chủ phiên, thời điểm bắt đầu và mốc dừng dự kiến. |
| FR05 | Chốt phiên theo yêu cầu hoặc sự kiện. | Thời lượng, phí, ưu đãi, khoản hoàn hoặc thu thêm. |
| FR06 | Nạp ví và tra cứu giao dịch. | Trạng thái lệnh nạp, biến động và số dư. |
| FR07 | Tính và hiển thị thưởng. | Tiến độ đến mốc tiếp theo, số phút khả dụng. |
| FR08 | Quản lý trạm, trụ và xử lý sự cố. | Trạng thái phục vụ và kết quả xử lý từng lịch, phiên. |

## Product Backlog hiện hành

P0 là mục bắt buộc khi bàn giao. P1 là mục tiếp theo trong phạm vi đồ án. Xem [bảng hoàn thành](pbi-completion.md) để đối chiếu mã nguồn và kiểm thử.

| PBI | Ưu tiên | Sprint | Đầu ra | Tiêu chí nghiệm thu |
|---|---|---|---|---|
| PBI-01 | P0 | 1 | Khởi tạo PostgreSQL và dữ liệu mẫu | Stack dev mới tạo sáu bảng và có tài xế, quản trị viên, trạm và trụ. |
| PBI-02 | P0 | 1 | Đăng ký, đăng nhập và phân quyền (FR02) | Phiên phải có chủ đã đăng nhập, tài nguyên riêng chỉ đọc hoặc sửa đúng quyền. TC02, TC17. |
| PBI-03 | P0 | 1 | Tra cứu trạm, giá và lịch trụ (FR01) | Tìm theo địa chỉ hoặc vị trí và thấy đúng trạng thái. TC01. |
| PBI-04 | P0 | 1 | Đặt, hủy lịch, thu và hoàn cọc (FR03) | Chặn lịch xung đột và hoàn cọc đúng mốc 60 phút. TC03–04, TC06–07. |
| PBI-05 | P0 | 2 | Mở, theo dõi và bàn giao phiên sạc (FR04–05) | Mỗi tài khoản và trụ chỉ có một phiên hoạt động, chốt đúng mốc bàn giao. TC02, TC05, TC08–11, TC17. |
| PBI-06 | P0 | 2 | Quyết toán, lịch sử ví và thưởng (FR05–07) | Ví, cọc và thưởng khớp biên nhận kể cả khi gửi lại yêu cầu. TC11–13. |
| PBI-07 | P0 | 2 | Nạp ví qua cổng mô phỏng (FR06) | Chỉ lệnh thành công ghi có và mỗi lệnh chỉ ghi có một lần. TC14. |
| PBI-08 | P1 | 2 | Quản trị trạm, trụ và xử lý sự cố (FR08) | Phiên bị sự cố được miễn phí, cọc hoàn một lần và trụ mở lại sau xác nhận. TC15–16. |
| PBI-09 | P0 | 2 | Observer cho phiên đã quyết toán | Thông báo sau commit, có lý do đóng phiên và không phát lại khi gọi dừng lặp. Observer lỗi không ảnh hưởng biên nhận. |
| PBI-10 | P0 | 2 | Hồi quy và bàn giao stack | Có lệnh chạy, kết quả theo nhóm và kịch bản demo có thể tái hiện. |

Tích hợp OCPP, đo điện năng từ thiết bị và thanh toán ngân hàng thật thuộc backlog mở rộng. Bản bàn giao dùng trụ và cổng nạp mô phỏng.

## Tiêu chí nghiệm thu phi chức năng

| Mã | Thuộc tính | Điều kiện đạt |
|---|---|---|
| NFR01 | Nhất quán | Hai yêu cầu xung đột chạy đồng thời chỉ tạo một lịch hoặc một phiên hợp lệ. Không có lần thu cọc thừa. |
| NFR02 | Phân quyền | Đổi mã lịch hoặc mã phiên trong yêu cầu không cho phép thao tác trên dữ liệu của người khác. |
| NFR03 | Đúng thời điểm | Tác vụ chạy muộn vẫn tính tiền đến mốc bàn giao thực tế. Ghi riêng thời điểm xử lý để kiểm tra. |
| NFR04 | Khả năng phục hồi | Gửi lại thông báo nạp hoặc yêu cầu chốt trả về cùng kết quả. Không cộng ví hoặc cấp thưởng lần hai. |
| NFR05 | Khả năng truy vết | Từ mã phiên có thể tính lại phí theo giá đã lưu, kiểm tra phút thưởng và xác định giao dịch ví liên quan. |

Khi trụ mất kết nối, thời điểm ngắt điện thực tế phải được thiết bị xác nhận. Hệ thống ghi nhận sai lệch để người vận hành xử lý. Mốc tính phí không được kéo dài theo độ trễ xử lý.
