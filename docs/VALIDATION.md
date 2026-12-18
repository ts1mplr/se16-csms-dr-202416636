# Điều kiện nghiệm thu

Kiểm tra tính duy nhất bằng yêu cầu đồng thời, tính đúng hạn qua `end_time` và `processed_at`, đối chiếu ví bằng tổng giao dịch `success` và kiểm tra phần dư tích lũy nhỏ hơn 18.000 giây. Observer ghi đúng một sự kiện cho mỗi phiên đã quyết toán trong bài kiểm tra tích hợp.

[Checklist hồi quy](../tests/regression-checklist.md) · [Kết quả và bằng chứng](test-execution-report.md)
