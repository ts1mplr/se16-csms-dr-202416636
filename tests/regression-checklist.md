# Checklist hồi quy

Chạy trên stack dev với dữ liệu thử nghiệm. Ghi commit, ngày, môi trường và kết quả theo từng nhóm vào [báo cáo thực thi](../docs/test-execution-report.md). Đánh dấu mục khi đã kiểm tra trong cùng đợt. Với mục lỗi hoặc bị chặn, ghi mã ca, bước tái hiện và bằng chứng vào báo cáo.

| Kiểm tra | Thực hiện | Điều kiện đạt |
|---|---|---|
| [ ] Dựng từ mã nguồn | Build Compose, kiểm tra `/api/health` và `/api/stations`. | Nginx phục vụ UI/API, PostgreSQL có đủ lược đồ và dữ liệu seed, gateway nhận được lệnh. |
| [ ] Unit và kiến trúc | Chạy `python -m unittest discover -s tests -v` trong backend. | Mọi test thành công, gồm làm tròn phí, chính sách cọc, Observer và ranh giới các tầng. |
| [ ] Tra cứu và quyền | TC01–02, TC17 và kiểm tra trang admin với tài khoản thường. | Tìm được trạm, trả đúng lịch, chặn truy cập thiếu đăng nhập hoặc sai chủ. |
| [ ] Tuyến đường | TC01-R1–R4, unit định tuyến backend và frontend. | Tuyến, khoảng cách, đoạn tiếp cận và lỗi khớp API; tuân theo chiều đường và cấm rẽ được hỗ trợ. |
| [ ] Lịch và cọc | TC03–04, TC06–07, TC10. | Chặn lịch trùng, cho hai khung giờ nối nhau, thu một khoản cọc, hoàn đúng ngưỡng và giữ cọc khi vắng mặt. |
| [ ] Phiên và bàn giao | TC05, TC08–09. | Chặn phiên đồng thời, sạc được trước lượt sau và tính phí đến đúng giờ bàn giao. |
| [ ] Quyết toán và thưởng | TC11–13. | Ví 0 vẫn dùng được thưởng, các mốc thưởng và phần dư chính xác, dừng lặp trả một biên nhận. |
| [ ] Nạp ví | TC14 và smoke gateway. | Hủy/thất bại giữ số dư, thành công ghi có một lần, kết quả trùng không cộng lại. |
| [ ] Sự cố và mở lại | TC15–16. | Phiên bị ảnh hưởng miễn phí, giữ phút thưởng, hoàn cọc đúng một lần, mở lại trụ nhận phiên mới. |
| [ ] Đối soát | So sánh trước/sau theo TC13 hoặc TC15 và mở trang Hồ sơ. | Tổng giao dịch thành công khớp biến động ví. Phí phiên khớp thời lượng trả tiền và đơn giá đã lưu. |
| [ ] Observer | Kiểm tra log hoặc subscriber ASGI theo mã phiên. | Có một sự kiện cho mỗi phiên đã commit, rollback không phát, khi observer lỗi vẫn phát đến subscriber còn lại. |
| [ ] Kiểm thử hồi quy | TC-H01–TC-H07 và TC-H08 UI. | Dữ liệu và quyền sai trả lỗi tiếng Việt; biên nhận, cọc, mốc dừng, điều hướng, bộ lọc và quản trị nhất quán. |
| [ ] UI | Chạy Playwright và đi qua các dòng [UI test case](ui-test-cases.md). | Các luồng điều hướng, tải lại phiên, dừng, nạp và quản trị cho kết quả mong đợi. Ghi riêng ca Playwright và ca thủ công. |

[Lệnh chạy](README.md) · [TC01–17](../docs/functional-test-cases.md) · [Báo cáo lỗi](../docs/bug-report.md)
