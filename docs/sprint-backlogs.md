# Sprint Backlogs

Các mã PBI nối với [Product Backlog](product-backlog.md) và [bảng kết quả](pbi-completion.md). Thứ tự các task phản ánh phụ thuộc giữa các đầu việc.

## Sprint 1 · Nền tảng và đặt lịch

| Task | PBI | Đầu việc | Điều kiện hoàn thành |
|---|---|---|---|
| S1-01 | PBI-01 | Đồng bộ mô hình, DDL, migration và seed | Dựng PostgreSQL với sáu bảng và dữ liệu mẫu. |
| S1-02 | PBI-02 | Đăng ký, xác thực và phân quyền | Xác thực tài xế, giới hạn quyền quản trị và kiểm tra tài nguyên sai chủ. |
| S1-03 | PBI-03 | Tìm trạm và hiển thị lịch | Trang bản đồ và API trả giá, trạng thái và khung giờ. |
| S1-04 | PBI-04 | Đặt, hủy và đối chiếu cọc | TC03–04 và TC06–07 bao phủ tranh chấp lịch và các mức hoàn cọc. |

## Sprint 2 · Phiên sạc, nạp ví và vận hành

| Task | PBI | Đầu việc | Điều kiện hoàn thành |
|---|---|---|---|
| S2-01 | PBI-05 | Mở phiên và xử lý bàn giao | Giữ đúng một phiên và kết thúc đúng mốc. |
| S2-02 | PBI-06 | Quyết toán cọc, ví và thưởng | Đối chiếu phí, phần dư và biên nhận khi dừng lặp. |
| S2-03 | PBI-07 | Kết nối gateway mô phỏng | Kiểm tra hủy, thất bại, thành công và gửi lại kết quả. |
| S2-04 | PBI-08 | Quản trị trụ và hoàn tiền sự cố | TC15–16 bao phủ miễn phí, hoàn cọc và mở lại. |
| S2-05 | PBI-09 | Quan sát phiên đã quyết toán | Kiểm tra commit, rollback, observer lỗi và thông báo duy nhất. |
| S2-06 | PBI-10 | Hồi quy và bàn giao | Có bằng chứng từng bộ kiểm tra và lệnh dựng lại stack. |
