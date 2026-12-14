# Evidence kiểm thử CSMS — Checklist #25

- Ngày lập báo cáo: 14/12/2026.
- Ngày và giờ chụp ảnh: không được ghi trong ảnh. Lịch sử đặt chỗ trong ảnh hiển thị các ngày 12/12/2026, nhưng không đủ để xác định chính xác thời điểm chụp.
- Commit lưu các ảnh trên nhánh này: `e69a70a`.
- Commit của ứng dụng tại thời điểm chụp: không xác định được từ ảnh.
- Môi trường thể hiện trong ảnh: giao diện web CSMS.
- Bộ ca tham chiếu: [Functional Test Cases](functional-test-cases.md).

## Kết quả đối chiếu ảnh

| Mã ca | Kỳ vọng | Kết quả quan sát được | Trạng thái | Bằng chứng |
| --- | --- | --- | --- | --- |
| FT-03 | Nạp 100.000 VND làm số dư tăng đúng 100.000 VND. | Ảnh trước hiển thị số dư 1.239.206 VND. Ảnh sau hiển thị 1.339.206 VND. Mức tăng là 100.000 VND. | Pass theo ảnh | [Trước khi nạp](evidence/FT-03-before.png.png), [sau khi nạp](evidence/FT-03-after.png.png) |
| FT-05 | Tìm `ho tay` và xem được trạm Hồ Tây. | Ảnh hiển thị từ khóa `ho tay`, trạm “Trạm sạc Hồ Tây – 12 Thanh Niên, Tây Hồ, Hà Nội”, đơn giá 35.000 VND/giờ và ba trụ. | Pass theo ảnh | [Kết quả tìm trạm](evidence/FT-05.png) |
| FT-06 | Đặt lịch 1 giờ thành công, trừ đúng tiền cọc và hiển thị lịch đã đặt. | Ảnh cho thấy bản đồ và danh sách trạm, nhưng chưa thể hiện kết quả đặt lịch, tiền cọc hoặc số dư sau đặt. | Chưa đủ bằng chứng để kết luận | [Ảnh bản đồ](evidence/FT-06.png) |

## Giới hạn bằng chứng hiện có

Ảnh hiện có xác nhận FT-03 và thao tác tìm trạm FT-05. Ảnh FT-06 chỉ cho thấy bản đồ và trụ sạc, chưa chứng minh đặt chỗ đã thành công. Chưa thể xác định ngày giờ chạy hoặc commit mã nguồn được kiểm thử từ các ảnh. Không suy ra kết quả cho các ca chưa có ảnh.
