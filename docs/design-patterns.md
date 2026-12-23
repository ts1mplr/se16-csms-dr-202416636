# Kỹ thuật thiết kế và phân bổ trách nhiệm

## 4.2. Các kỹ thuật thiết kế

| Thành phần | Kỹ thuật | Áp dụng |
|---|---|---|
| Giao diện | Tách màn hình và lớp gọi API | Màn hình chọn trụ hiển thị giờ khả dụng. Khi máy chủ báo xung đột, tải lại lịch trước khi cho đặt tiếp. |
| Dịch vụ web | Tách bộ định tuyến và dịch vụ nghiệp vụ | Bộ định tuyến kiểm tra đầu vào. Dịch vụ xác minh quyền và thực hiện thao tác trong hợp đồng. |
| Lưu trữ | Gom các thay đổi liên quan trong giao dịch | Khi thu cọc thất bại, hủy cả bản ghi lịch để tránh giữ chỗ sai. |
| Cổng nạp | Bộ chuyển đổi giao tiếp | Chuyển phản hồi riêng của nhà cung cấp sang mã lệnh, số tiền và trạng thái mà dịch vụ ví hiểu. |
| Quyết toán | Observer | Dịch vụ phát `SessionSettled` sau commit. Observer mặc định ghi mã phiên, trụ, lý do và mốc kết thúc vào log. |

## Observer khi phiên đã được quyết toán

[Dịch vụ phiên](../backend/app/services/session_service.py) tạo sự kiện từ dữ liệu đã flush, còn [transaction](../backend/app/db/transaction.py) chỉ chuyển sự kiện sang [các observer](../backend/app/services/session_events.py) sau khi commit thành công. Dừng tay, bàn giao, hết nguồn chi trả và sự cố dùng chung điểm phát. Yêu cầu dừng lặp đọc lại biên nhận; rollback bỏ thông báo đang chờ.

Observer chạy trong tiến trình và phục vụ theo dõi vận hành. Một observer có thể hủy đăng ký. Nếu một observer lỗi, các observer còn lại vẫn nhận sự kiện và kết quả ví đã commit giữ nguyên. Nhật ký không lưu thông tin tài khoản hay số dư. Các phép thử nằm ở [unit](../backend/tests/test_session_observers.py) và [smoke ASGI](../tests/smoke/test_csms_e2e.py).

## 4.3. Thiết kế ca sử dụng

| Luồng | Điểm vào FastAPI | Xử lý nghiệp vụ và dữ liệu |
|---|---|---|
| Tra cứu trạm | `routers/stations.py` | `services/station_service.py`, truy vấn trạm và trụ. |
| Đặt và hủy | `routers/reservations.py` | `services/reservation_service.py`, lịch và sổ giao dịch ví. |
| Mở và chốt phiên | `routers/sessions.py` | `services/session_service.py`, phiên sạc, ví và thưởng. |
| Nạp và tra cứu ví | `routers/wallet.py` | Tạo lệnh nạp và xử lý webhook qua `db/queries/payments.py`. |


UC08 và UC09 dùng dịch vụ quản lý trụ để thay đổi trạng thái Charger. Khi ngừng trụ, dịch vụ này phối hợp với dịch vụ phiên và lịch để giải quyết từng khoản hoàn theo BRL11.

## Kiểm tra điều kiện mở phiên

![Hình 4.3. Sơ đồ hoạt động kiểm tra điều kiện khởi tạo phiên](figures/170.png)

Hình 4.3. Sơ đồ hoạt động kiểm tra điều kiện khởi tạo phiên

Ở bước kiểm tra quyền, hệ thống tìm lịch trên đúng trụ tại thời điểm máy chủ nhận yêu cầu. Nếu đang trong khung giờ đã giữ, danh tính phải trùng chủ lịch. Nếu chưa có lịch hiệu lực, tài xế có thể sạc ngay đến giờ bàn giao.

Bước cuối tính cả cọc của chính lịch đang dùng. Một tài xế đã trả đủ cọc vẫn có thể mở phiên dù số dư ví sau đặt bằng 0. Cọc của một lịch tương lai khác không được dùng cho phiên hiện tại.

## Tranh chấp khi mở phiên

Để tránh hai yêu cầu cùng vượt qua bước kiểm tra, dịch vụ lấy khóa giao dịch PostgreSQL chung qua synchronize, làm mới ORM entity đã tải, xử lý phiên đến hạn và khóa hàng cần ghi qua query module. CRUD trụ/trạm có thể tranh chấp với các nghiệp vụ này cũng dùng khóa chung. Ràng buộc duy nhất trên các phiên hoạt động là lớp bảo vệ cuối cùng.
