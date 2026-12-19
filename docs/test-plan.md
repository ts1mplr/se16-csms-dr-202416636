# Kế hoạch kiểm thử

Dựng stack dev trống, chạy unit, bộ tích hợp nghiệp vụ, mô phỏng nạp và kiểm tra UI. Khi thất bại, so sánh số dư, lịch và biên nhận trước khi lặp lại. Đạt khi không có khoản ghi trùng, sai chủ sở hữu hoặc vượt thời điểm bàn giao.

| Nhóm | Cách kiểm tra | Dữ liệu và điều kiện đạt |
|---|---|---|
| Unit và build | Kiểm thử Python, unit Node và Docker build | Phí làm tròn đúng, chính sách hoàn đúng, observer phát sau commit, khung giờ mặc định và production build hợp lệ. |
| Nghiệp vụ | ASGI, PostgreSQL với schema riêng và đồng hồ giả lập | Chạy toàn bộ TC01–17, đối soát số dư với bút toán, mỗi phiên phát đúng một sự kiện. |
| Gateway | HTTP qua Nginx và gateway mô phỏng | Dùng tài khoản dev mới cho ba trạng thái, gửi lại kết quả và kiểm tra số dư. |
| UI | Playwright và kiểm tra thủ công | Dùng tài khoản dev, ghi riêng ca tự động và các dòng kiểm tra thủ công. |

Khi kết thúc, ghi phiên bản, môi trường, nhóm đạt, nhóm còn chờ và mọi phát hiện vào [báo cáo thực thi](test-execution-report.md). Dùng [ma trận](traceability-matrix.md) để chọn ca và [hồi quy](../tests/regression-checklist.md) để ghi lần chạy.

Kiểm tra thêm TC01-R1–R4 cho định tuyến, gồm unit backend/frontend và kiểm tra bản đồ thực tế. Ghi rõ kết quả và ảnh chụp của từng ca.
