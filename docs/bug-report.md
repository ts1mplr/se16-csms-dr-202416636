# Báo cáo lỗi CSMS

| Mã | Phát hiện | Xử lý và bằng chứng |
|---|---|---|
| BUG-01 | Cần chốt đúng thời điểm khi tác vụ nền chạy sau giờ bàn giao. | TC08–09 đối chiếu thời điểm kết thúc, thời điểm xử lý và tổng phí. Phiên tiếp tục khi còn nguồn chi trả và chưa đến lượt kế tiếp. |
| BUG-02 | Điều kiện tạo lịch và mức hoàn cọc cần cùng mốc một giờ. | UI và API dùng ngưỡng 60 phút. TC07 thử đúng ngưỡng và ASGI thử trường hợp thiếu hai giây. |
| BUG-03 | Giờ đặt mặc định có thể bỏ qua mốc nửa giờ gần nhất. | Unit frontend kiểm tra năm đầu vào, gồm sát mốc phút 30 và qua nửa đêm. |
| BUG-04 | Một mô-đun khởi tạo dữ liệu tự import chính nó và báo lỗi vòng lặp. | Backend dùng `app.db.session` cho ORM và `app.core.config` cho cấu hình. Kiểm tra import FastAPI, khởi tạo DB và Alembic sau khi dọn các đường dẫn cũ. |

[Kết quả thực thi](test-execution-report.md) · [Ca nghiệm thu](functional-test-cases.md) · [Ảnh chạy trên stack dev](evidence/README.md)
