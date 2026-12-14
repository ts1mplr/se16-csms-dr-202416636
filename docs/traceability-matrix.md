# Ma trận truy vết yêu cầu — CSMS

Ma trận liên kết [đặc tả nghiệp vụ](../AGENTS.md), [Product Backlog](./product-backlog.md), mã nguồn và [ca kiểm thử tích hợp](./integration-test-cases.md). Có thể tra theo mã UC hoặc EB để tìm phần cần kiểm tra khi yêu cầu thay đổi, hoặc tìm theo mã IT để xác định yêu cầu bị ảnh hưởng khi một ca kiểm thử thất bại.

**Phạm vi** gồm 16 mục backlog, 9 use case và 8 trường hợp biên. Mã IT chỉ đến kịch bản đã mô tả trong tài liệu. Kết quả chạy cần đối chiếu riêng với [báo cáo thực thi](./test-execution-report.md).

## 1. Từ yêu cầu đến triển khai và kiểm thử

| Yêu cầu | Product Backlog | Thành phần chính | Ca tích hợp | Kết quả cần kiểm tra |
| --- | --- | --- | --- | --- |
| Khởi tạo hệ thống | PBI-001, PBI-002 | [Model](../backend/app/models/), [Seed](../backend/app/seed.py) | IT-01 | Có đủ sáu bảng và dữ liệu mẫu. Khởi động lại không tạo bản ghi mẫu trùng. |
| UC-01 · Tài khoản và ví | PBI-003, PBI-004, PBI-007 | [Xác thực](../backend/app/routers/auth.py), [Ví](../backend/app/routers/wallet.py), [Phân quyền](../backend/app/deps.py) | IT-02, IT-04 | Đăng ký và đăng nhập thành công. Ví tăng đúng số VND đã nạp. Tài khoản thường không truy cập được chức năng quản trị. |
| UC-02 · Bản đồ và tìm trạm | PBI-005, PBI-006 | [Bản đồ](../frontend/app/src/pages/MapPage.tsx), [API trạm](../backend/app/routers/stations.py) | IT-03 | Tìm được trạm theo địa chỉ không dấu. Kiểm tra thêm trên giao diện việc chọn trạm, hiển thị giá, trạng thái và lịch trụ. |
| UC-03 · Đặt trước | PBI-008 | [Đặt lịch](../backend/app/services/reservation_service.py), [Tính phí](../backend/app/services/pricing.py) | IT-05, IT-06 | Lịch hợp lệ trừ đúng một khoản cọc theo thời lượng và đơn giá. Hai lịch trùng giờ trên cùng trụ không thể cùng thành công. |
| UC-04 · Hủy lịch | PBI-009 | [Hủy lịch](../backend/app/services/reservation_service.py) | IT-07, IT-08 | Hủy trước ít nhất một giờ được hoàn 100%, dưới một giờ được hoàn 50%. Lịch chuyển sang `closed`. |
| UC-05 · Bắt đầu sạc | PBI-010, PBI-011 | [Phiên sạc](../backend/app/services/session_service.py), [Tra cứu lịch](../backend/app/db/queries/reservations.py) | IT-09, IT-10, IT-12 | Chỉ chủ lịch được bắt đầu trong giờ giữ chỗ. Khách phải đáp ứng điều kiện 15 phút trước lượt kế tiếp. |
| UC-06 · Kết thúc và thanh toán | PBI-011, PBI-012 | [Quyết toán](../backend/app/services/session_service.py), [Thanh toán](../backend/app/models/payment.py) | IT-09, IT-11 | Khách dừng bằng token của phiên. Chủ lịch dừng sớm được hoàn cọc dư. Phiên hoàn tất có một khoản thanh toán và trụ được giải phóng. |
| UC-07 · Nhường trụ | PBI-014 | [Ticker](../backend/app/services/ticker.py), [Quyết toán](../backend/app/services/session_service.py) | IT-13 | Phiên trước kết thúc và ngừng tính phí đúng giờ bắt đầu lịch kế tiếp dù ticker chạy muộn. |
| UC-08 · Sạc quá giờ | PBI-013, PBI-014 | [Ticker](../backend/app/services/ticker.py), [Quyết toán](../backend/app/services/session_service.py) | IT-14 | Hết khung giờ đặt chưa làm phiên dừng. Khi chốt phiên, ví chỉ bị trừ thêm phần phí vượt cọc. Xem giới hạn hai giờ ở mục 3. |
| UC-09 · Quản trị trạm và trụ | PBI-004, PBI-015, PBI-016 | [Quản trị](../backend/app/routers/admin.py), [Trạng thái trụ](../backend/app/services/charger_service.py) | IT-04, IT-16 | Chỉ quản trị viên được thao tác. Khi chuyển trụ sang `offline`, hệ thống miễn phí phiên bị ngắt và hoàn toàn bộ cọc bị ảnh hưởng trong cùng giao dịch. |

## 2. Truy vết trường hợp biên

| Mã | Use case | Ca tích hợp | Điều kiện và kết quả mong đợi |
| --- | --- | --- | --- |
| EB-01 | UC-05 | IT-10 | Còn 10 phút trước lịch tiếp theo, khách bị từ chối và không phát sinh phiên. |
| EB-02 | UC-05, UC-07 | IT-09, IT-13 | Với lịch lúc 04:00, khách được bắt đầu đúng 03:45 và chỉ trả phí 15 phút. Kiểm tra cả hai mốc trong cùng phiên. |
| EB-03 | UC-03, UC-07 | IT-15 | Hết giờ đặt mà chủ lịch không đến, lịch đóng với tiền hoàn bằng 0. Trụ rảnh nếu không có phiên khác. |
| EB-04 | UC-05 | IT-12 | Chủ lịch 03:00–04:00 đến lúc 03:20 vẫn được sạc. Người khác và khách bị chặn. |
| EB-05 | UC-06 | IT-11 | Bắt đầu lúc 03:00 và dừng lúc 03:30 trong lịch một giờ thì hoàn phần cọc của 30 phút còn lại và trả trụ ngay. |
| EB-06 | UC-07, UC-08 | IT-14 | Lịch kết thúc lúc 04:00, phiên vẫn chạy lúc 04:05 và dừng lúc 04:15 khi lịch sau bắt đầu. |
| EB-07 | UC-03, UC-05 | IT-06 (đặt lịch) | Hai yêu cầu đặt trùng chỉ tạo một lịch và trừ cọc một lần. Cần kiểm tra riêng hai yêu cầu mở phiên đồng thời trên một trụ. |
| EB-08 | UC-09 | IT-16 | Tắt trụ có phiên đang chạy và lịch sắp tới. Kiểm tra phí phiên bằng 0, từng khoản cọc được hoàn đúng một lần, các lịch đóng và trụ ở trạng thái `offline`. |

## 3. Phạm vi cần kiểm tra bổ sung

Các điểm dưới đây cần đối chiếu ngoài những ca IT đã dẫn. Có thể dùng [kịch bản đầu cuối](./test-scenario.md) và [bộ kiểm thử smoke](../tests/smoke/test_csms_e2e.py) làm điểm xuất phát.

| Liên quan | Việc cần xác minh |
| --- | --- |
| PBI-003, PBI-007 | Đối chiếu đổi mật khẩu và nạp ví với `test_auth_register_login_change_password_and_wallet`. Kiểm tra riêng lịch sử thanh toán của từng tài khoản. |
| UC-02, UC-09 | Kiểm tra thao tác chọn marker, thêm, sửa, xóa trạm và trụ, cùng số liệu tổng quan quản trị. IT-03, IT-04 và IT-16 chỉ bao phủ một phần các luồng này. |
| EB-07 | Gửi đồng thời hai yêu cầu bắt đầu trên cùng trụ rảnh. Xác nhận chỉ một yêu cầu thành công và chỉ có một phiên `charging` trong cơ sở dữ liệu. |
| UC-07, UC-08 | [Ticker](../backend/app/services/ticker.py) có thêm giới hạn hai giờ mà UC-08 trong đặc tả chưa nêu. Cần thống nhất quy tắc khi lịch kế tiếp bắt đầu sau giới hạn này và kiểm tra cả trường hợp một chu kỳ phát hiện đồng thời hai mốc. |

Khi cập nhật yêu cầu, thay đổi đồng thời dòng UC, các dòng EB liên quan và mã ca kiểm thử. Với IT-13 đến IT-15, hàm chạy một chu kỳ trong mã nguồn hiện tại là `run_cycle()`, trong khi tài liệu tích hợp dùng tên `run_tick_once`.
