# Sprint 2 · Phiên sạc, nạp ví và vận hành

Bản đối chiếu theo CSMS hiện hành. Báo cáo sprint của thiết kế cũ có thể xem ở ref `216ab62`.

| Task | PBI | Bàn giao | Điều kiện xác minh |
|---|---|---|---|
| S2-01 | PBI-05 / US-03 | Đã có mở phiên, bảo toàn quyền giữ chỗ và chốt tự động. | TC05, TC08–11 và TC17 kiểm tra tranh chấp, mốc bàn giao và quyền. |
| S2-02 | PBI-06 / US-03, US-05 | Đã có quyết toán ví, cọc, thưởng và lịch sử. | TC11–13 kiểm tra phút thưởng, biên nhận và gửi lại yêu cầu. |
| S2-03 | PBI-07 / US-04 | Đã có gateway mô phỏng và đối soát trạng thái. | TC14 và smoke gateway kiểm tra ghi có duy nhất. |
| S2-04 | PBI-08 / US-06 | Đã có quản lý trụ, xử lý sự cố và mở lại. | TC15–16 kiểm tra miễn phí, hoàn cọc và trạng thái trụ. |
| S2-05 | PBI-09 | Đã có Observer cho phiên quyết toán. | Unit kiểm tra commit/rollback, smoke ASGI kiểm tra dừng tay, bàn giao, hết tiền và sự cố. |
| S2-06 | PBI-10 | Đã có gói bàn giao và checklist hồi quy. | [Release](release.md), [báo cáo thực thi](test-execution-report.md) và [checklist hồi quy](../tests/regression-checklist.md). |

Có bằng chứng triển khai cho 6/6 PBI được đối chiếu trong sprint. Phần mở rộng OCPP và thanh toán thật được ghi ở [Product Backlog](product-backlog.md).
