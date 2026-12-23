# Mục tiêu của tác nhân

| Mã | Tác nhân | Nhu cầu | Giá trị | Ca sử dụng | PBI |
|---|---|---|---|---|---|
| US-01 | Tài xế | Tra giá và lịch trụ gần mình | Chọn điểm sạc khả dụng | UC01 | PBI-03 |
| US-02 | Tài xế | Đặt và hủy lịch | Chủ động thời gian, biết cọc và tiền hoàn | UC02–03 | PBI-04 |
| US-03 | Tài xế | Sạc trực tiếp hoặc theo lịch, dừng và xem phí | Chỉ trả phần ngoài thưởng | UC04–05 | PBI-05, PBI-06 |
| US-04 | Tài xế | Nạp ví và tra trạng thái lệnh | Biết khi nào số dư có thể dùng | UC06 | PBI-07 |
| US-05 | Tài xế | Xem lịch sử và tiến độ tích lũy | Đối chiếu phí, cọc, ví và phút thưởng | UC07 | PBI-06 |
| US-06 | Quản trị viên | Quản lý tài nguyên và cô lập trụ lỗi | Giải phóng lịch và khôi phục quyền lợi | UC08–09 | PBI-08 |

## Điều kiện chấp nhận

| Mã | Có thể nghiệm thu khi | Ca kiểm chứng |
|---|---|---|
| US-01 | Tìm theo địa chỉ hoặc vị trí, xem giá và lịch từng trụ, tính tuyến ô tô và thấy gợi ý đặt trước khi trụ bận. | TC01, TC01-R1–R4, UI UC01 |
| US-02 | Cọc đủ mới ghi lịch, trùng trụ hoặc tài khoản trả 409 và khoảng giao nhau, thiếu cọc nêu khoản thiếu. Hủy trước giờ hẹn hoàn 100% khi còn ít nhất 60 phút hoặc 50% khi ít hơn. | TC03–04, TC06–07, TC10, TC-H02 |
| US-03 | Phiên có chủ, dùng quyền lịch nếu còn hiệu lực, dùng thưởng trước. Hiển thị mốc dừng theo máy chủ, chốt đúng mốc bàn giao hoặc hết nguồn, dừng lặp trả một biên nhận. | TC02, TC05, TC08–13, TC17, TC-H01, TC-H03 |
| US-04 | Nạp số nguyên 1–100.000.000 đồng. Hủy/thất bại giữ số dư, chỉ thành công ghi có một lần, từ chối sửa liên kết/chữ ký. | TC14, TC-H04 |
| US-05 | Xem đúng lịch, phiên và giao dịch của mình, lọc theo khoảng ngày, mở biên nhận với giá đã lưu, phí, cọc, hoàn, thu thêm và thưởng. | TC11–13, TC17, TC-H01, TC-H05 |
| US-06 | Chỉ admin quản lý trạm/trụ, mã không trùng, giá lưu ở lịch và phiên. Sự cố miễn phí, hoàn đủ cọc còn hiệu lực và chỉ mở lại sau xác nhận. | TC15–16, TC-H06 |

[Xem đặc tả ca kiểm thử](functional-test-cases.md).
