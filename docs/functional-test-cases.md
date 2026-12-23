# Kịch bản nghiệm thu

Các bảng sau mô tả kết quả mong đợi của thiết kế. Mỗi ca dùng dữ liệu độc lập. Đơn giá mặc định là 40.000 đồng/giờ. Thời gian ghi theo đồng hồ của trạm.

| Mã | Tình huống và thao tác | Kết quả cần quan sát |
|---|---|---|
| TC01 | Tìm trạm có trụ A rảnh đến 14:00, trụ B ngừng phục vụ. | Hiện đúng giá, mốc 14:00 và trạng thái B. Không mở phiên tại B. |
| TC02 | Người chưa đăng nhập gửi yêu cầu mở phiên. | Yêu cầu đăng nhập. Không có phiên thiếu chủ. |
| TC03 | Hai tài xế cùng đặt trụ A từ 14:00 đến 15:00. | Chỉ một lịch và một khoản cọc 40.000 đồng được ghi. |
| TC04 | Một người đã đặt A 14:00–15:00. Thử đặt B lúc 14:59, sau đó lúc 15:00. | Từ chối yêu cầu đầu. Chấp nhận yêu cầu sau nếu trụ rảnh và ví đủ. |
| TC05 | Một tài khoản cùng lúc mở hai trụ rảnh. | Chỉ một phiên bắt đầu. Phiên còn lại bị từ chối. |
| TC06 | Ví 30.000 đồng, thưởng 60 phút. Đặt lịch một giờ. | Thiếu 10.000 đồng tiền cọc. Ví và thưởng giữ nguyên. |
| TC07 | Cọc 40.000 đồng, lịch 14:00. Thử hủy lúc 13:00 và 13:01 trên hai bộ dữ liệu. | Hoàn lần lượt 40.000 và 20.000 đồng. Từ 14:00 từ chối hủy. |
| TC08 | Tài xế trực tiếp đến 13:50 trước lượt 14:00. Tác vụ chốt chạy lúc 14:00:03. | Cho sạc 10 phút. Mốc chốt 14:00. Phí làm tròn 6.667 đồng nếu không có thưởng. |

## Kiểm thử quyết toán và phục hồi

| Mã | Tình huống và thao tác | Kết quả cần quan sát |
|---|---|---|
| TC09 | Đặt 14:00–15:00, cọc 40.000 đồng, ví sau cọc còn 80.000 đồng. Lượt sau lúc 16:30. | Giữ một phiên suốt 150 phút. Tổng phí 100.000 đồng, thu thêm 60.000 đồng, còn 20.000 đồng. |
| TC10 | Chủ lịch vắng mặt từ 14:00 đến 15:00. Người khác thử mở lúc 14:20. | Từ chối lúc 14:20. Hết giờ, đóng lịch vắng mặt, giữ cọc và không cấp thưởng. |
| TC11 | Ví 0 đồng, còn 30 phút thưởng, không đặt trước. | Cho mở phiên và dừng sau 30 phút nếu không có lượt sau. Không phát sinh phí hay tích lũy. |
| TC12 | Đã tích 240 phút, phiên mới trả phí 480 phút. | Cấp 120 phút thưởng sau chốt và giữ dư 120 phút. Thưởng mới dùng từ phiên sau. |
| TC13 | Dùng dữ liệu Lan ở mục 3.2. Gửi hai yêu cầu dừng cùng phiên. | Một biên nhận, hoàn một lần 40.000 đồng. Có 60 phút thưởng và 30 phút tích lũy. |
| TC14 | Ví có 20.000 đồng. Cổng gửi hai xác nhận của một lệnh nạp 80.000 đồng. | Số dư 100.000 đồng. Lệnh sai chữ ký không làm tăng tiền. |
| TC15 | Trụ lỗi sau 50 phút. Cọc 80.000 đồng, ban đầu có 30 phút thưởng và 270 phút tích lũy. | Phí 0 đồng, hoàn đủ 80.000 đồng, còn 30 phút thưởng và 270 phút tích lũy. |
| TC16 | Trụ lỗi có hai lịch tương lai. Quản trị viên gửi lại lệnh ngừng trụ. | Mỗi lịch chỉ hoàn một lần. Chỉ cho phép đặt lại sau khi trụ được mở. |
| TC17 | Người dùng đổi mã phiên trên yêu cầu dừng thành mã của người khác. | Từ chối thao tác, không thay đổi phiên hay ví của chủ phiên. |

## Đối chiếu yêu cầu chất lượng

TC03–05 kiểm tra NFR01. TC02 và TC17 kiểm tra NFR02. TC08 kiểm tra NFR03. TC13–16 kiểm tra NFR04. Với NFR05, đối chiếu số dư đầu kỳ và tổng giao dịch thành công với số dư cuối kỳ, sau đó tính lại thưởng từ từng biên nhận.

## Bổ sung UC01: tuyến đường

| Mã | Tình huống và thao tác | Kết quả cần quan sát |
|---|---|---|
| TC01-R1 | Chọn trạm và điểm xuất phát trong vùng Hà Nội. | Hiện tuyến đường ô tô, danh sách đường và khoảng cách; có thể xóa tuyến. |
| TC01-R2 | Chọn điểm nằm ngoài đường ô tô. | Vẽ đoạn tiếp cận nét đứt; khoảng cách đường ô tô không cộng đoạn tiếp cận. |
| TC01-R3 | Gọi API với trạm không tồn tại, tọa độ sai hoặc không có tuyến. | Nhận lỗi tương ứng; giao diện thông báo lỗi khi yêu cầu thất bại. |
| TC01-R4 | Kiểm tra đường một chiều và cấm rẽ trong dữ liệu thử. | Tuyến tuân theo chiều và hạn chế rẽ được hỗ trợ; xem [unit định tuyến](../backend/tests/test_routing.py). |

Các ca trên mô tả kỳ vọng hiện tại; kết quả của đợt chạy cũ không tự động chứng minh các ca mới.

## Kiểm thử hồi quy

| Mã | Tình huống | Kết quả mong đợi |
|---|---|---|
| TC-H01 | Đọc phiên không tồn tại, phiên thuộc người khác, mã vượt BIGINT. | 404 tiếng Việt cho hai ca đầu, 422 khi mã không hợp lệ. |
| TC-H02 | Ví 0 đặt trụ, hai yêu cầu cùng lịch hoặc trùng tài khoản, thử thời điểm không có múi giờ. | Thiếu cọc nêu khoản thiếu theo đồng, lỗi trùng nêu khoảng giao nhau, chỉ một cọc; thời điểm thiếu múi giờ trả 422. |
| TC-H03 | Sạc, tải lại, có mốc bàn giao hoặc hết nguồn, hủy hộp xác nhận rồi dừng. | API trả mốc và lý do, vẫn còn phiên khi hủy xác nhận, một hóa đơn khi dừng. |
| TC-H04 | Nạp 0, -1, 1,5, chữ, boolean và vượt trần; sửa liên kết, gửi chữ ký sai Unicode. | Từ chối bằng lỗi tiếng Việt, liên kết sai trả HTML 403, số dư không đổi. |
| TC-H05 | Mở lịch sử, lọc ngày không có dữ liệu, xóa lọc, tra chi tiết phiên. | Đúng quyền sở hữu, lọc ngày đúng, biên nhận hiển thị đủ trường. |
| TC-H06 | Đồng thời đổi mã hai trụ thành cùng mã; đổi giá sau đặt; thử xóa trụ đã có lịch sử. | 200 và 409, giá phiên dùng giá đã đặt, xóa trả 409. |
| TC-H07 | Màn hình 375 px, đặt rồi hủy lịch; nhập tọa độ và giá sai; báo sự cố khi phiên chạy và mở lại. | Số dư nhìn thấy, không tràn ngang trang, hoàn cọc, lỗi nhập tiếng Việt, hóa đơn sự cố và có thể mở phiên mới. |

Các ca TC-H01–TC-H06 được kiểm tra bởi ASGI/HTTP và Playwright tương ứng; TC-H07 chạy trên trình duyệt dev. Xem [ca UI](../tests/ui-test-cases.md) và [báo cáo thực thi](test-execution-report.md).
