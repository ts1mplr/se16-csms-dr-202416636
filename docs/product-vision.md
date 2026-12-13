# Product Vision — CSMS (Hệ thống Quản lý Trạm Sạc Xe Điện)

## Tầm nhìn sản phẩm

CSMS hướng tới việc giúp người lái xe điện trả lời ba câu hỏi trước khi chọn trạm **“Sạc ở đâu? Khi nào có thể dùng trụ? Chi phí bao nhiêu?”** Trong môi trường giả lập, người lái có thể tìm trạm, đặt trước hoặc sạc ngay. Quản trị viên có thể xử lý sự cố tại trụ và theo dõi cách hệ thống giải quyết các phiên sạc, lịch đặt và khoản tiền liên quan.

## Vấn đề cần giải quyết

Một trụ đang rảnh vẫn có thể sắp đến giờ phục vụ người đã đặt trước. Nếu chỉ thấy trạng thái hiện tại, khách vãng lai khó biết mình có thể sạc được bao lâu. Người đặt trước cũng cần biết trụ có được giữ đúng giờ và tiền cọc sẽ được xử lý thế nào nếu họ hủy lịch, kết thúc sớm hoặc gặp sự cố.

## Người dùng và giá trị nhận được

| Đối tượng | Giá trị CSMS mang lại |
| --- | --- |
| Người lái có tài khoản | Tìm trạm theo địa chỉ trên bản đồ, xem giá và lịch trụ, nạp ví giả lập, đặt cọc để giữ chỗ hoặc bắt đầu sạc ngay khi đủ điều kiện. |
| Khách vãng lai | Sử dụng trụ đủ điều kiện mà không cần tài khoản và thanh toán sau phiên theo thời gian sạc thực tế. |
| Quản trị viên | Quản lý trạm và trụ, theo dõi lịch đặt, phiên sạc và thanh toán, đưa trụ gặp sự cố về trạng thái ngoại tuyến và tự động hoàn cọc cho các lịch bị ảnh hưởng. |

## Nguyên tắc sản phẩm

### Giữ đúng cam kết đặt chỗ

Hệ thống ngăn đặt trùng khung giờ và chỉ cho chủ lịch bắt đầu sạc trong thời gian giữ chỗ. Khách vãng lai được bắt đầu khi trụ rảnh, không bị giữ chỗ và còn ít nhất 15 phút trước lượt đặt tiếp theo hoặc trụ chưa có lượt đặt tiếp theo.

Ví dụ, nếu lượt sau bắt đầu lúc 04:00, khách có thể bắt đầu lúc 03:45. Hệ thống chốt phiên tại 04:00 để nhường trụ cho chủ lịch. Tương tự, người đang sạc theo lịch có thể tiếp tục sau giờ kết thúc đã đặt cho tới khi tự dừng hoặc đến giờ bắt đầu lượt kế tiếp.

### Giúp người dùng kiểm tra được chi phí

Chi phí tính bằng VND theo thời gian sạc thực tế nhân với đơn giá theo giờ của trạm, làm tròn đến hai chữ số thập phân. Tiền cọc bằng chi phí của toàn bộ khung giờ đã đặt.

- Hủy trước giờ bắt đầu ít nhất một giờ được hoàn 100% cọc. Hủy khi còn dưới một giờ được hoàn 50%.
- Kết thúc sớm trong khung giờ đặt được hoàn phần cọc chưa dùng và trụ được giải phóng ngay.
- Khi sạc quá giờ, người dùng trả thêm phần chi phí vượt tiền cọc. Nếu không đến và không hủy, người đặt mất toàn bộ cọc.

### Bảo vệ người dùng khi trụ gặp sự cố

Khi quản trị viên chuyển trụ sang ngoại tuyến, hệ thống dừng phiên đang chạy, miễn phí phiên bị ngắt, hoàn toàn bộ cọc cho các lịch bị ảnh hưởng và đóng các lịch đó trong cùng một giao dịch. Trụ chỉ nhận lịch hoặc phiên mới sau khi được mở lại.

## Phạm vi và tiêu chí thành công

CSMS mô phỏng hoạt động theo thời gian thực với bản đồ Leaflet và ví VND giả lập. Phạm vi hiện tại không bao gồm điều khiển thiết bị vật lý, đo điện năng theo kWh hay xử lý giao dịch tiền thật.

Nhóm đánh giá sản phẩm qua các kết quả có thể kiểm thử sau đây.

- Từ bản đồ mặc định, người dùng tìm được trạm theo địa chỉ và xem được đơn giá, trạng thái cùng lịch đặt của từng trụ trước khi quyết định.
- Khi hai yêu cầu cùng tranh một trụ để bắt đầu sạc hoặc đặt cùng khung giờ, chỉ một yêu cầu thành công.
- Phiên bị ngắt để nhường trụ được tính phí đúng đến giờ bắt đầu của lượt kế tiếp, kể cả khi tác vụ kiểm tra chạy muộn.
- Số dư ví, tiền cọc, tiền hoàn và khoản thanh toán khớp với từng tình huống trong [đặc tả nghiệp vụ](../AGENTS.md), kể cả khi trụ chuyển sang ngoại tuyến.

Các chức năng và thứ tự ưu tiên được trình bày trong [Product Backlog](./product-backlog.md). Các nhu cầu theo vai trò được mô tả trong [User Stories](./user-stories.md).
