# Bug Report — Báo cáo lỗi CSMS

## Trạng thái theo thiết kế hiện hành

| Mã | Trạng thái | Bằng chứng đối chiếu |
|---|---|---|
| BUG-01 | Yêu cầu đã thay đổi. BRL07 cho phép phiên dài hơn hai giờ. | TC08–09 kiểm tra mốc bàn giao và cách tính phí ở phiên kéo dài. |
| BUG-02 | Đã đồng bộ ngưỡng tối thiểu một giờ giữa UI và API. | ASGI thử ngưỡng đúng 60 phút và trường hợp thiếu hai giây. |
| BUG-03 | Đã sửa giờ mặc định sang mốc nửa giờ kế tiếp. | Unit frontend chạy năm mốc đầu vào, gồm trước và sau phút 30 và qua nửa đêm. |

[Báo cáo thực thi hiện hành](test-execution-report.md)

## Hồ sơ tái hiện của thiết kế trước

Các mục dưới đây giữ điều kiện và kết quả đã ghi tại thời điểm báo lỗi. Dùng ref `216ab62` hoặc lịch sử Git để đối chiếu tài liệu cũ khi cần.

---

## 1. Tổng hợp

| Mã | Phát hiện | Mức độ đề xuất | Trạng thái xác minh |
| --- | --- | --- | --- |
| BUG-01 | Ticker có thể tính phí quá 2 giờ khi hai mốc ngắt cùng đến hạn | Major | Đã kiểm tra phép tính, cần chạy tích hợp |
| BUG-02 | Khoảng dung sai 5 giây khi đặt lịch có thể khiến người dùng chỉ được hoàn 50% ngay sau khi đặt | Medium | Đã kiểm tra điều kiện biên, cần xác nhận chính sách |
| BUG-03 | Giờ đặt mặc định bỏ qua mốc nửa giờ kế tiếp | Minor | Đã tái hiện ở cấp hàm trên Node.js 24.24.0 |

Cả ba mục được ghi là đang mở trong đợt rà soát cũ. Mức độ dựa trên tác động đến phí sạc, tiền cọc và thao tác trên giao diện. Phần backend của đợt này đánh giá biểu thức với thời điểm cố định.

Báo cáo của nhóm khi đó ghi nhận 31 mục đạt và 5 mục chưa chạy hoặc bị chặn trên commit `1ceb648`. Ba phát hiện dưới đây thuộc đợt rà soát bổ sung. Các mốc giờ trong từng ca dùng cùng ngày và múi giờ.

## 2. BUG-01 · Phiên sạc có thể vượt giới hạn tính phí 2 giờ

**Phạm vi** — UC-07, UC-08 · TC-SES-02a và TC-SES-02b · Tác vụ nền

**Điều kiện và cách tái hiện**

1. Chuẩn bị trụ giá 60.000 VND/giờ và một lịch của B bắt đầu lúc 10:00:03. Dùng dữ liệu thử với thời điểm chính xác đến giây.
2. Cho A sạc tự do từ 08:00:00, ví đủ tiền. Đặt lần xử lý gần nhất lúc 09:59:59 và lần tiếp theo lúc 10:00:04. Khi đó giới hạn hai giờ và giờ bắt đầu lịch của B đều đã đến hạn trong cùng chu kỳ.
3. Chạy một chu kỳ ticker trên dữ liệu này. Kiểm tra thời điểm kết thúc, tổng phí, số dư của A và số giao dịch thanh toán.

| Giá trị | Kỳ vọng theo giới hạn hai giờ | Kết quả tính theo nhánh xử lý lịch kế tiếp |
| --- | ---: | ---: |
| Thời điểm kết thúc | 10:00:00 | 10:00:03 |
| Thời lượng | 7.200 giây | 7.203 giây |
| Phí | 120.000 VND | 120.050 VND |

**Bằng chứng.** Trong [ticker.py](../backend/app/services/ticker.py), hàm `run_cycle` xử lý lịch kế tiếp trước giới hạn thời lượng. Biểu thức ở dòng 58 chọn 10:00:03, còn dòng 139 cho 10:00:00. Chạy [compute_amount](../backend/app/services/pricing.py) với hai mốc trên cho chênh lệch 50 VND. Khi [settle_session](../backend/app/services/session_service.py) chuyển phiên sang `completed`, bước kiểm tra giới hạn sau đó chỉ truy vấn các phiên còn `charging`. Khoản chênh lệch là kết quả tính cục bộ, cần đối chiếu thêm giao dịch ghi vào cơ sở dữ liệu.

**Đề xuất xử lý.** Chọn mốc sớm nhất giữa giờ bắt đầu lịch kế tiếp và thời điểm bắt đầu phiên cộng hai giờ trước khi quyết toán.

**Kiểm thử lại.** Đặt giờ của B lần lượt ở 09:59:58, 10:00:00 và 10:00:03. Giờ kết thúc tương ứng phải là 09:59:58, 10:00:00 và 10:00:00. Chạy thêm một chu kỳ và xác nhận mỗi phiên chỉ phát sinh một lần thanh toán.

## 3. BUG-02 · Ngưỡng tạo lịch và ngưỡng hoàn đủ cọc lệch nhau

**Phạm vi** — UC-03, UC-04 · TC-RES-02 · Đặt và hủy lịch

**Điều kiện và cách tái hiện**

1. Chuẩn bị ví 100.000 VND và một trụ trống giá 60.000 VND/giờ. Cố định thời điểm kiểm tra ở 08:00:00.
2. Thử đặt một giờ, bắt đầu lúc 08:59:58. Nếu tạo thành công, hủy ngay tại cùng thời điểm mô phỏng.
3. Đối chiếu điều kiện tạo lịch, số tiền hoàn và số dư. Khôi phục dữ liệu trước mỗi lần thử.

**Kỳ vọng.** Theo [README](../README.md), người dùng phải đặt trước ít nhất một giờ. Nếu áp dụng đúng ngưỡng công bố, yêu cầu lúc còn 59 phút 58 giây bị từ chối và ví giữ nguyên 100.000 VND.

**Kết quả kiểm tra.** [ReservationDialog.tsx](../frontend/app/src/components/ReservationDialog.tsx) và [reservation_service.py](../backend/app/services/reservation_service.py) cùng cho phép dung sai 5 giây. Điều kiện hoàn đủ cọc dùng ngưỡng 3.600 giây. Bảng dưới ghi kết quả đánh giá riêng hai biểu thức ở dòng 39 và 115 của service, với cọc 60.000 VND và cùng một thời điểm tham chiếu.

| Thời gian còn lại | Kiểm tra thời gian tạo lịch | Hoàn nếu hủy ngay |
| --- | --- | ---: |
| 59 phút 54 giây | Từ chối | — |
| 59 phút 55 giây | Cho qua | 30.000 VND |
| 59 phút 59 giây | Cho qua | 30.000 VND |
| 60 phút | Cho qua | 60.000 VND |

Nếu các điều kiện khác đều đạt, ví trong ví dụ còn 70.000 VND sau khi hủy. Chính sách hoàn 50% dưới một giờ phù hợp với UC-04. Điểm cần xác nhận là khoảng dung sai khi tạo lịch có chủ đích hay không.

**Đề xuất xử lý và kiểm thử lại.** Nếu giữ quy tắc trong README, thống nhất ngưỡng tạo lịch ở cả hai phía là 3.600 giây. Nếu giữ dung sai để bù độ trễ, mô tả rõ trong tài liệu và hiển thị mức tiền hoàn trước khi người dùng xác nhận hủy. Chạy lại bốn mốc trên, ghi riêng giờ máy chủ nhận lệnh đặt và lệnh hủy.

## 4. BUG-03 · Giờ mặc định bỏ qua mốc nửa giờ

**Phạm vi** — UC-03 · Hộp thoại đặt chỗ

**Cách tái hiện.** Mở hộp thoại đặt chỗ lúc 08:10. Giao diện cộng một giờ rồi gọi `roundUpToNextHalfHour` với đầu vào 09:10. Theo tên hàm, mốc nửa giờ kế tiếp là 09:30. Hàm trả về 10:00, khiến người dùng phải chỉnh tay nếu muốn chọn 09:30.

Để tái hiện ở cấp hàm, chạy lệnh sau tại thư mục gốc dự án với Node.js 24.24.0.

```bash
node --input-type=module -e "import {roundUpToNextHalfHour as round,toDateTimeInputValue as fmt} from './frontend/app/src/lib/format.ts'; console.log(fmt(round(new Date('2026-12-14T09:10'))))"
```

Kết quả đã quan sát là `2026-12-14T10:00`. Các đầu vào bổ sung cũng cho thấy sai lệch tập trung ở phút 01 đến 29.

| Đầu vào của hàm | Mốc kế tiếp kỳ vọng | Thực tế |
| --- | --- | --- |
| 09:01 | 09:30 | 10:00 |
| 09:29 | 09:30 | 10:00 |
| 09:30 | 10:00 | 10:00 |
| 09:45 | 10:00 | 10:00 |
| 23:10 | 23:30 cùng ngày | 00:00 ngày hôm sau |

**Nguyên nhân và hướng sửa.** Trong [format.ts](../frontend/app/src/lib/format.ts), hàm chỉ cộng 30 phút khi số phút bằng 0. Với mọi giá trị khác, hàm cộng đủ để sang giờ tiếp theo. Chọn phút 30 khi số phút hiện tại nhỏ hơn 30, còn lại chuyển sang đầu giờ tiếp theo. Kiểm tra lại trên [hộp thoại đặt chỗ](../frontend/app/src/components/ReservationDialog.tsx), bao gồm cả ngày kết thúc khi lịch kéo dài qua nửa đêm.

## 5. Theo dõi sau khi sửa

Sáu cảnh báo oxlint trong báo cáo thực thi gồm một cảnh báo về cách xuất component, bốn cảnh báo cập nhật state trong effect và một cảnh báo về danh sách phụ thuộc của effect. Theo dõi các cảnh báo này trong đợt rà soát frontend. Các ca chưa chạy tiếp tục theo [Test Plan](./test-plan.md) và [kịch bản E2E](./test-scenario.md).

Khi xác nhận hoặc đóng từng mục, ghi mã commit, môi trường, thời điểm, dữ liệu đầu vào và kết quả kiểm thử lại. Với BUG-01 và BUG-02, đính kèm phản hồi API và biến động số dư. Với BUG-03, lưu kết quả hàm và ảnh hộp thoại đặt chỗ.
