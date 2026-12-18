# Sprint 1 · Nền tảng và đặt lịch

Bản đối chiếu theo CSMS hiện hành. Báo cáo sprint của thiết kế cũ có thể xem ở ref `216ab62`.

| Task | PBI | Bàn giao | Điều kiện xác minh |
|---|---|---|---|
| S1-01 | PBI-01 | Đã có lược đồ, migration và dữ liệu mẫu. | Dựng stack dev mới và kiểm tra API đọc được trạm. |
| S1-02 | PBI-02 | Đã có tài khoản, xác thực và phân quyền. | TC02 và TC17 kiểm tra bắt buộc đăng nhập và chủ phiên. |
| S1-03 | PBI-03 / US-01 | Đã có danh sách trạm, bản đồ và lịch trụ. | TC01, smoke qua Nginx và ca UI UC01. |
| S1-04 | PBI-04 / US-02 | Đã có đặt lịch, chống trùng, thu và hoàn cọc. | TC03–04 và TC06–07 kiểm tra lịch, tranh chấp và hai mức hoàn. |

Có bằng chứng triển khai cho 4/4 PBI được đối chiếu trong sprint. Xem [ma trận](traceability-matrix.md) và [kết quả thực thi](test-execution-report.md) để xác định nhóm đã chạy trên môi trường bàn giao.
