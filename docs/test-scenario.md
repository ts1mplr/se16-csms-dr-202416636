# Nhóm tình huống

TC01–07 kiểm tra tra cứu, đăng nhập và giữ chỗ. TC08–10 kiểm tra giới hạn theo thời gian. TC11–14 kiểm tra thưởng và nạp ví. TC15–17 kiểm tra phục hồi và phân quyền.

| Kịch bản | Luồng chính | Điều kiện đạt | Ca liên quan |
|---|---|---|---|
| SC01 · Chọn và giữ trụ | Tìm trạm, xem tuyến và lịch, đăng nhập, đặt lịch, hủy lịch | Trạm và tuyến hiển thị; lịch không xung đột; cọc hoàn theo thời điểm | TC01, TC01-R1–R4, TC02–04, TC06–07 |
| SC02 · Sạc và đối soát | Mở phiên, theo dõi, dừng hoặc bàn giao, xem biên nhận và thưởng | Một phiên hợp lệ, chốt đúng mốc, phí và số dư khớp | TC05, TC08–13, TC17 |
| SC03 · Nạp và xử lý sự cố | Tạo lệnh nạp, nhận kết quả từ gateway; báo trụ lỗi và mở lại | Ví chỉ ghi có một lần; quyền lợi được hoàn và trụ được mở lại | TC14–16 |

Chi tiết từng ca ở [kiểm thử chức năng](functional-test-cases.md) và [tích hợp](integration-test-cases.md); trạng thái thực thi ở [báo cáo](test-execution-report.md).
