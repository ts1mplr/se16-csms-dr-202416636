# Ca kiểm thử tích hợp

Các ca dưới đây mô tả hành vi mong đợi; trạng thái thực thi ở [báo cáo](test-execution-report.md). Bộ ASGI dùng PostgreSQL trong schema riêng và đồng hồ giả lập. Bộ gateway dùng stack dev và tạo dữ liệu thử trong database dev. [Lệnh chạy](../tests/README.md).

| Mã | Thành phần và dữ liệu | Thao tác | Kết quả mong đợi | Tự động hóa |
|---|---|---|---|---|
| IT01 | API, dịch vụ lịch, PostgreSQL; hai tài xế đủ tiền | Gửi đồng thời hai yêu cầu cùng trụ, cùng khung giờ | Một lịch thành công, yêu cầu kia xung đột; chỉ thu một cọc | [ASGI](../tests/smoke/test_csms_e2e.py), TC03 |
| IT02 | API, dịch vụ lịch và ví | Đặt hai khung liền nhau; hủy lịch ở hai phía ngưỡng 60 phút | Cho phép lịch liền nhau; hoàn đủ hoặc một nửa theo thời điểm | ASGI, TC04/07 |
| IT03 | API, ticker, phiên và ví; đồng hồ giả lập | Mở phiên trước lịch kế tiếp rồi chạy ticker sau mốc bàn giao | Chốt tại giờ bàn giao, phí tính đến mốc đó; thời điểm xử lý ghi riêng | ASGI, TC08–09 |
| IT04 | API, phiên, ví, thưởng và observer | Dừng phiên hai lần và đối chiếu số dư, biên nhận, sự kiện | Một quyết toán, kết quả lặp nhất quán; sự kiện sau commit không trùng | ASGI, TC11–13 |
| IT05 | Nginx, backend, gateway và PostgreSQL; tài khoản dev mới | Tạo lần lượt lệnh hủy, thất bại, thành công; gửi lại từng kết quả | Hai lệnh đầu không tăng ví; lệnh thành công cộng một lần, lịch sử đúng trạng thái | [Gateway HTTP](../tests/smoke/gateway.py), TC14 |
| IT06 | API quản trị, trụ, lịch, phiên và ví | Báo trụ lỗi rồi gửi lại và mở trụ | Hoàn quyền lợi một lần, không thu phí phiên lỗi, trụ mở lại được | ASGI, TC15–16 |
| IT07 | API, quyền sở hữu và PostgreSQL | Tài xế gửi mã phiên của người khác để dừng | Từ chối; phiên và ví chủ sở hữu không thay đổi | ASGI, TC17 |
| IT08 | Schema, seed và database kiểm thử | Kiểm tra schema thiếu cột bắt buộc và chạy seed hai lần | Schema thiếu cột bị từ chối; không tạo tài khoản seed trùng | ASGI |

Kiểm thử API đường đi với dữ liệu trạm và trình duyệt thực tế chưa có ca tích hợp tự động riêng; [unit định tuyến](../backend/tests/test_routing.py) kiểm tra đồ thị, còn [TC01-R1–R4](functional-test-cases.md#bổ-sung-uc01-tuyến-đường) mô tả kiểm tra bổ sung.
