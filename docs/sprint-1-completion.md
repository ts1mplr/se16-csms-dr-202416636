> Hồ sơ lịch sử của bản trước khi thiết kế lại. Xem [đặc tả hiện hành](README.md) và [kết quả kiểm thử mới](test-report.md).

# Sprint 1 — Mức độ hoàn thành

**Checklist dòng 41 · Dự án CSMS**

Sprint 1 xây dựng nền tảng dữ liệu, tài khoản và ví giả lập, bản đồ trạm sạc, đặt chỗ và hoàn cọc. Theo [Product Backlog](product-backlog.md), 9/9 PBI được đánh dấu Done (100%). Theo [Sprint Backlog](sprint-backlogs.md), 12/12 task được đánh dấu hoàn thành.

## Kết quả theo PBI

| PBI | Nội dung bàn giao | User Story | Task Sprint 1 | Trạng thái backlog |
| --- | --- | --- | --- | --- |
| PBI-001 | Tạo sáu bảng PostgreSQL và kết nối khi khởi động | Nền tảng dùng chung | S1-01, S1-02 | Done |
| PBI-002 | Khởi tạo tài khoản quản trị và dữ liệu trạm sạc | Hỗ trợ US-04, US-05 | S1-03 | Done |
| PBI-003 | Đăng ký, đăng nhập và đổi mật khẩu | US-01, US-02 | S1-04, S1-05 | Done |
| PBI-004 | Phân quyền khách, người dùng và quản trị viên | Dùng chung | S1-06 | Done |
| PBI-005 | Hiển thị bản đồ Leaflet và tìm trạm theo địa chỉ | US-04, US-05 | S1-08, S1-12 | Done |
| PBI-006 | Xem đơn giá, trạng thái trụ và lịch đặt | US-05 | S1-09, S1-12 | Done |
| PBI-007 | Nạp ví giả lập và xem lịch sử thanh toán | US-03 | S1-07 | Done |
| PBI-008 | Đặt khung giờ, chặn lịch trùng và trừ tiền cọc | US-06 | S1-10, S1-12 | Done |
| PBI-009 | Hủy lịch và hoàn cọc theo thời điểm hủy | US-07 | S1-11 | Done |

## Đối chiếu khi nghiệm thu

- Tra cứu mã nguồn và các task liên quan trong [bảng truy vết theo PBI](pbi-completion.md).
- PBI-002: **đã thống nhất 38 trụ** — khớp `backend/app/seed.py` và [dữ liệu kiểm thử](test-data.md) (số 36 trụ trong backlog cũ là lỗi thời).
- PBI-009: nhánh hoàn 50% khi hủy còn dưới một giờ chưa được chạy trong đợt kiểm thử được ghi tại [báo cáo thực thi](test-execution-report.md), ca TC-RES-02.