# Mức độ hoàn thành theo User Story / PBI — CSMS

Tài liệu này tổng hợp tiến độ của 16 Product Backlog Item (PBI) thuộc 5 Epic trong hai Sprint của CSMS (dòng 40 checklist). Bảng đối chiếu liên kết từng PBI với User Story, nhiệm vụ kỹ thuật và mã nguồn ở phiên bản `c24f6cdc`.

---

## 1. Tổng hợp theo Sprint

Nhóm đánh dấu **Done cho 16/16 PBI** trong [Product Backlog](./product-backlog.md). Tỷ lệ hoàn thành mỗi Sprint bằng số PBI có trạng thái Done chia cho tổng số PBI được phân vào Sprint đó.

| Sprint | Phạm vi | PBI hoàn thành | Tỷ lệ | Task hoàn thành | SP theo PBI | SP theo task |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Sprint 1 | PBI-001 đến PBI-009 | 9/9 | 100% | 12/12 | 40 | 38 |
| Sprint 2 | PBI-010 đến PBI-016 | 7/7 | 100% | 14/14 | 52 | 54 |
| **Tổng cộng** | **5 Epic** | **16/16** | **100%** | **26/26** | **92** | **92** |

Hai cột Story Point (SP) được cộng độc lập từ [Product Backlog](./product-backlog.md) và [Sprint Backlogs](./sprint-backlogs.md). Hai tài liệu cùng ghi nhận 92 SP, nhưng phân bổ chênh 2 SP ở mỗi Sprint. Tỷ lệ trên dựa vào trạng thái từng PBI.

[User Stories](./user-stories.md) mô tả 15 câu chuyện người dùng gắn với 9 use case. Bảng dưới ghép các mã theo nội dung và tiêu chí chấp nhận. Một câu chuyện có thể liên quan đến nhiều PBI. Các hạng mục nền tảng được ghi rõ phạm vi hỗ trợ.

## 2. Sprint 1 — Nền tảng, bản đồ và đặt chỗ

**9/9 PBI hoàn thành** thuộc EP-01 (4), EP-02 (2) và EP-03 (3).

| PBI | Nội dung | User Story liên quan | Task chính | Minh chứng triển khai |
| --- | --- | --- | --- | --- |
| PBI-001 | Tạo sáu bảng PostgreSQL và kết nối khi khởi động | Nền tảng dùng chung | S1-01, S1-02 | [Mô hình dữ liệu](../backend/app/models/), [khởi động](../backend/app/main.py) |
| PBI-002 | Khởi tạo tài khoản quản trị và dữ liệu trạm | Hỗ trợ US-04, US-05 | S1-03 | [Dữ liệu mẫu](../backend/app/seed.py) |
| PBI-003 | Đăng ký, đăng nhập và đổi mật khẩu | US-01, US-02 | S1-04, S1-05 | [API tài khoản](../backend/app/routers/auth.py) |
| PBI-004 | Phân quyền khách, người dùng và quản trị viên | Dùng chung, gồm US-10 và US-13 đến US-15 | S1-06 | [Kiểm tra quyền](../backend/app/deps.py) |
| PBI-005 | Hiển thị bản đồ và tìm kiếm theo địa chỉ | US-04, US-05 | S1-08, S1-12 | [Bản đồ](../frontend/app/src/pages/MapPage.tsx) |
| PBI-006 | Xem trạng thái trụ và lịch đặt tại trạm | US-05 | S1-09, S1-12 | [Chi tiết trạm](../backend/app/routers/stations.py) |
| PBI-007 | Nạp tiền và xem lịch sử thanh toán | US-03 | S1-07, S2-14 | [Ví](../backend/app/routers/wallet.py), [trang cá nhân](../frontend/app/src/pages/ProfilePage.tsx) |
| PBI-008 | Đặt khung giờ và trừ cọc | US-06 | S1-10, S1-12, S2-11 | [Đặt chỗ](../backend/app/services/reservation_service.py) |
| PBI-009 | Hủy lịch và hoàn cọc theo thời điểm hủy | US-07 | S1-11, S2-09 | [Hủy lịch](../backend/app/services/reservation_service.py) |

Các task S2-09, S2-11 và S2-14 bổ sung đồng bộ trạng thái, kiểm soát tranh chấp và giao diện lịch sử. Mỗi PBI được tính một lần theo Sprint mà Product Backlog chỉ định.

## 3. Sprint 2 — Phiên sạc, tác vụ nền và quản trị

**7/7 PBI hoàn thành** thuộc EP-04 (5) và EP-05 (2).

| PBI | Nội dung | User Story liên quan | Task chính | Minh chứng triển khai |
| --- | --- | --- | --- | --- |
| PBI-010 | Bắt đầu sạc theo lịch hoặc sạc tự do | US-08, US-09 | S2-01, S2-03, S2-11 | [Mở phiên](../backend/app/services/session_service.py) |
| PBI-011 | Khách bắt đầu và dừng phiên bằng token | US-10, US-11 | S2-02, S2-04 | [API phiên sạc](../backend/app/routers/sessions.py) |
| PBI-012 | Kết thúc phiên, tính phí và hoàn phần cọc dư | US-11 | S2-04, S2-05, S2-14 | [Tính phí](../backend/app/services/pricing.py), [quyết toán](../backend/app/services/session_service.py) |
| PBI-013 | Tiếp tục sạc sau giờ đặt và thu phần vượt cọc | US-11, US-12 | S2-06, S2-07 | [Đối soát phiên](../backend/app/services/session_service.py) |
| PBI-014 | Tự ngắt phiên, xử lý lịch vắng mặt và đồng bộ trụ | US-12 | S2-07, S2-08, S2-09 | [Ticker](../backend/app/services/ticker.py) |
| PBI-015 | Đưa trụ vào bảo trì, ngắt phiên và hoàn cọc | US-15 | S2-10 | [Quản lý trạng thái trụ](../backend/app/services/charger_service.py) |
| PBI-016 | Thống kê, tra cứu lịch sử và quản lý trạm, trụ | US-13, US-14 | S2-12, S2-13 | [API quản trị](../backend/app/routers/admin.py), [giao diện quản trị](../frontend/app/src/pages/AdminPage.tsx) |

## 4. Đối chiếu trước nghiệm thu

[Báo cáo thực thi](./test-execution-report.md) tại commit `1ceb648` ghi nhận 31/36 hạng mục đạt, 0 thất bại và 5 chưa chạy hoặc bị chặn. Trạng thái Done trong backlog phản ánh tiến độ nhóm đã ghi nhận. Các điểm dưới đây cần được đối chiếu khi nghiệm thu phiên bản bàn giao.

| PBI | Điểm cần xác nhận | Căn cứ |
| --- | --- | --- |
| PBI-002 | Backlog ghi 14 trạm và 36 trụ. Danh sách khởi tạo trong mã nguồn chứa 14 trạm và 38 trụ. Cần thống nhất số trụ dùng làm tiêu chí nghiệm thu. | [Dữ liệu mẫu](../backend/app/seed.py) |
| PBI-008, PBI-009 | Kiểm tra giờ gợi ý khi đặt, ngưỡng báo trước một giờ và mức hoàn 50% khi hủy sát giờ. | TC-RES-02, [BUG-02 và BUG-03](./bug-report.md) |
| PBI-011, PBI-014 | Xác nhận quy tắc 15 phút với khách, thời điểm nhường trụ và xử lý lịch vắng mặt. | TC-TIC-01, TC-TIC-02 trong [báo cáo thực thi](./test-execution-report.md) |
| PBI-012 đến PBI-014 | Đối chiếu phí vượt cọc và thời điểm ngắt khi giới hạn hai giờ và lịch tiếp theo cùng đến hạn trong một chu kỳ. | TC-SES-02, [BUG-01](./bug-report.md) |
