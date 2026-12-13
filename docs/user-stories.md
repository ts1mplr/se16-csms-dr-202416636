# User Stories — CSMS (Hệ thống Quản lý Trạm Sạc Xe Điện — Giả lập)

Tài liệu này đặc tả danh sách **User Stories** của dự án CSMS (Dòng 5 checklist bàn giao), được ánh xạ trực tiếp từ 9 Use Case (`UC-01`..`UC-09`), 8 trường hợp biên (`EB-01`..`EB-08`) trong [`AGENTS.md`](../AGENTS.md) và mã nguồn thực tế ở Backend (`backend/app/`) và Frontend (`frontend/app/src/`).

---

## 1. Các vai trò (Actors) trong hệ thống

| Vai trò | Mô tả | Cơ chế xác thực |
| --- | --- | --- |
| **Guest** *(Khách vãng lai)* | Người dùng chưa đăng nhập, xem bản đồ và sạc nhanh không qua ví | `user_id = NULL`, nhận `guest_token` (HMAC-SHA256) qua header `X-Guest-Token` |
| **User** *(Người dùng đã đăng nhập)* | Chủ xe có tài khoản và ví giả lập VND | JWT Bearer Token (`Authorization: Bearer <token>`) |
| **Admin** *(Quản trị viên)* | Quản lý trạm, trụ sạc và theo dõi toàn bộ giao dịch | JWT Bearer Token với `is_admin = true` |
| **System Ticker** *(Tác vụ nền)* | Tiến trình nền tự động kiểm tra mỗi `5 giây` (`TICK_INTERVAL_SECONDS`) | Chạy nội bộ trong lifespan của [`backend/app/main.py`](../backend/app/main.py) |

---

## 2. Danh sách User Stories theo Epic

### Epic 1 — Tài khoản & Ví giả lập (`UC-01`)

| Mã US | User Story | Tiêu chí nghiệm thu (Acceptance Criteria) | Nguồn cài đặt |
| --- | --- | --- | --- |
| **US-01** | Là **khách**, tôi muốn **đăng ký tài khoản** bằng tên đăng nhập và mật khẩu để sử dụng ví và tính năng đặt trước. | - `username` tối thiểu 3 ký tự, `password` tối thiểu 6 ký tự.<br>- Từ chối nếu `username` đã tồn tại; mật khẩu được hash bằng Argon2.<br>- Trả về `access_token` và `user` (`balance = 0`). | [`routers/auth.py`](../backend/app/routers/auth.py), [`RegisterPage.tsx`](../frontend/app/src/pages/RegisterPage.tsx) |
| **US-02** | Là **người dùng**, tôi muốn **đăng nhập và đổi mật khẩu** để bảo vệ tài khoản và duy trì phiên làm việc. | - Đăng nhập qua `POST /api/auth/login` nhận JWT Bearer Token (mặc định `ACCESS_TOKEN_EXPIRE_MINUTES=720`).<br>- Đổi mật khẩu qua `POST /api/auth/change-password` yêu cầu đúng mật khẩu hiện tại và mật khẩu mới `>= 6` ký tự. | [`routers/auth.py`](../backend/app/routers/auth.py), [`LoginPage.tsx`](../frontend/app/src/pages/LoginPage.tsx), [`ProfilePage.tsx`](../frontend/app/src/pages/ProfilePage.tsx) |
| **US-03** | Là **người dùng**, tôi muốn **nạp tiền VND vào ví giả lập** và xem **lịch sử thanh toán** để chi trả cho đặt cọc và phiên sạc. | - Số tiền nạp là số nguyên `> 0` và `<= 100.000.000` VND (`TopUpIn`).<br>- Cộng trực tiếp vào `users.balance` (`NUMERIC(12, 0)`).<br>- Giao diện hỗ trợ các mức chọn nhanh (`50.000`, `100.000`, `500.000`, `1.000.000` ₫) và xem lịch sử tại `/profile`. | [`routers/wallet.py`](../backend/app/routers/wallet.py), [`TopUpDialog.tsx`](../frontend/app/src/components/TopUpDialog.tsx) |

### Epic 2 — Bản đồ & Tìm kiếm trạm sạc (`UC-02`)

| Mã US | User Story | Tiêu chí nghiệm thu (Acceptance Criteria) | Nguồn cài đặt |
| --- | --- | --- | --- |
| **US-04** | Là **người dùng hoặc khách vãng lai**, tôi muốn **xem toàn bộ trạm sạc trên bản đồ Leaflet** tại màn hình mặc định để nắm vị trí và trạng thái sẵn sàng. | - Truy cập `/` hiển thị ngay bản đồ OpenStreetMap với marker theo `lat`, `lon` của 14 trạm seed.<br>- Hiển thị `address`, `price_per_hour`, số trụ và số trụ `available`. | [`routers/stations.py`](../backend/app/routers/stations.py), [`StationMap.tsx`](../frontend/app/src/components/StationMap.tsx), [`MapPage.tsx`](../frontend/app/src/pages/MapPage.tsx) |
| **US-05** | Là **người dùng hoặc khách vãng lai**, tôi muốn **tìm kiếm trạm theo địa chỉ tiếng Việt** (có dấu hoặc không dấu) và xem chi tiết từng trụ. | - `GET /api/stations?q=...` hỗ trợ tìm không phân biệt hoa/thường và bỏ dấu tiếng Việt (kể cả `đ` → `d`).<br>- Chọn trạm sẽ focus bản đồ và hiển thị danh sách trụ (`available`, `charging`, `offline`), phiên đang chạy và các lịch đặt hiện tại/sắp tới. | [`routers/stations.py`](../backend/app/routers/stations.py), [`ChargerCard.tsx`](../frontend/app/src/components/ChargerCard.tsx) |

### Epic 3 — Đặt trước khung giờ & Hoàn cọc (`UC-03`, `UC-04`)

| Mã US | User Story | Tiêu chí nghiệm thu (Acceptance Criteria) | Nguồn cài đặt |
| --- | --- | --- | --- |
| **US-06** | Là **người dùng**, tôi muốn **đặt trước khung giờ sạc** cho một trụ cụ thể để chắc chắn có trụ khi tới trạm. | - Trụ không ở trạng thái `offline`.<br>- Thời lượng đặt từ `15 phút` (`MIN_RESERVATION_MINUTES`) đến `24 giờ` (`MAX_RESERVATION_HOURS`) và đặt trước ít nhất `1 giờ`.<br>- Không trùng lịch `booked` khác (`SELECT ... FOR UPDATE` trên trụ).<br>- Trừ ngay `deposit_amount = ROUND(hours * price_per_hour, 2)` từ ví; từ chối nếu số dư không đủ. | [`reservation_service.py`](../backend/app/services/reservation_service.py), [`ReservationDialog.tsx`](../frontend/app/src/components/ReservationDialog.tsx) |
| **US-07** | Là **người dùng**, tôi muốn **hủy lịch đặt trước** và nhận lại tiền cọc theo thời gian báo trước. | - Hủy trước `start_time >= 1 giờ`: hoàn **100%** cọc.<br>- Hủy trước `start_time < 1 giờ` (trước khi phiên bắt đầu): hoàn **50%** cọc.<br>- Chuyển `status = 'closed'`, cập nhật `refund_amount` và cộng lại vào `users.balance`. | [`reservation_service.py`](../backend/app/services/reservation_service.py), [`ProfilePage.tsx`](../frontend/app/src/pages/ProfilePage.tsx) |

### Epic 4 — Phiên sạc thời gian thực & Tác vụ nền (`UC-05`, `UC-06`, `UC-07`, `UC-08`)

| Mã US | User Story | Tiêu chí nghiệm thu (Acceptance Criteria) | Nguồn cài đặt |
| --- | --- | --- | --- |
| **US-08** | Là **người dùng đã đặt chỗ**, tôi muốn **bắt đầu sạc trong khung giờ đã đặt** (kể cả khi đến muộn) để sử dụng trụ đã giữ. | - Trong khung giờ `booked`, chỉ chủ lịch (`user_id == res.user_id`) được mở phiên trên trụ; các User khác và Guest bị chặn.<br>- Hỗ trợ đến muộn trong khung giờ (`EB-04`) mà vẫn sạc được tới `end_time`. | [`session_service.py`](../backend/app/services/session_service.py), [`ChargerCard.tsx`](../frontend/app/src/components/ChargerCard.tsx) |
| **US-09** | Là **người dùng không đặt chỗ**, tôi muốn **sạc tự do trên trụ trống** khi ví đủ số dư tối thiểu 1 giờ sạc. | - Kiểm tra trụ `available`, không bị giữ chỗ hiện tại và ví đủ tối thiểu chi phí 1 giờ sạc.<br>- Tạo `sessions` với `status = 'charging'` và cập nhật trụ sang `charging`. | [`session_service.py`](../backend/app/services/session_service.py), [`MapPage.tsx`](../frontend/app/src/pages/MapPage.tsx) |
| **US-10** | Là **khách vãng lai**, tôi muốn **sạc ngay không cần đăng nhập** khi trụ trống và thanh toán khi kết thúc. | - Bị chặn nếu còn `< 15 phút` (`GUEST_BLOCK_MINUTES`) tới lượt đặt kế tiếp (`EB-01`).<br>- Backend trả `guest_token`; Frontend lưu tạm trong `localStorage` (`activeSession.ts`) và gửi `X-Guest-Token` khi dừng phiên. | [`session_service.py`](../backend/app/services/session_service.py), [`activeSession.ts`](../frontend/app/src/lib/activeSession.ts) |
| **US-11** | Là **người dùng hoặc khách vãng lai**, tôi muốn **chủ động dừng phiên sạc** và được quyết toán minh bạch theo thời lượng thực tế. | - `total_amount = ROUND(((end_time - start_time)/3600) * price_per_hour, 2)`.<br>- Nếu sạc theo lịch đặt và dừng sớm (`EB-05`): trừ phần thực dùng vào cọc, hoàn cọc dư vào ví và đóng lịch.<br>- Nếu sạc quá giờ (`EB-06`): trừ thêm `extra_amount = MAX(0, total_amount - deposit_amount)` khi kết thúc.<br>- Ghi bản ghi `payment` 1-1 với phiên và trả trụ về `available`. | [`session_service.py`](../backend/app/services/session_service.py), [`pricing.py`](../backend/app/services/pricing.py) |
| **US-12** | Là **hệ thống (`ticker`)**, tôi cần **tự động ngắt phiên và thu cọc no-show** theo đồng hồ thực để đảm bảo công bằng lịch đặt. | - Chạy mỗi `5 giây`: ngắt phiên đang chạy khi chạm `next_res.start_time` (`EB-02`), ngắt phiên quá `2 giờ`, và thu 100% cọc các lịch `booked` quá `end_time` không ai tới sạc (`EB-03`). | [`ticker.py`](../backend/app/services/ticker.py) |

### Epic 5 — Quản trị trạm, trụ & vận hành (`UC-09`)

| Mã US | User Story | Tiêu chí nghiệm thu (Acceptance Criteria) | Nguồn cài đặt |
| --- | --- | --- | --- |
| **US-13** | Là **Admin**, tôi muốn **xem thống kê tổng quan và lịch sử giao dịch toàn hệ thống** tại `/admin` để giám sát vận hành. | - Hiển thị số trạm, trạng thái trụ, phiên đang sạc, lịch đang giữ, tổng doanh thu và tổng tiền hoàn.<br>- Xem danh sách phiên sạc, đặt trước và thanh toán qua 4 tab trên giao diện `/admin`. | [`routers/admin.py`](../backend/app/routers/admin.py), [`AdminPage.tsx`](../frontend/app/src/pages/AdminPage.tsx) |
| **US-14** | Là **Admin**, tôi muốn **thêm, sửa, xóa trạm sạc và trụ sạc** để cập nhật hạ tầng trạm. | - Thêm/sửa trạm (`address`, `lat`, `lon`, `price_per_hour`) và trụ (`code`).<br>- Chặn xóa trạm/trụ nếu đã phát sinh lịch sử phiên sạc hoặc đặt chỗ. | [`routers/admin.py`](../backend/app/routers/admin.py), [`AdminPage.tsx`](../frontend/app/src/pages/AdminPage.tsx) |
| **US-15** | Là **Admin**, tôi muốn **chuyển trụ sang `offline` (bảo trì) hoặc mở lại `available`** an toàn trong 1 transaction. | - Khi chuyển `offline` (`EB-08`): ngắt ngay phiên đang chạy (hoàn 100% cho User / miễn phí 0 ₫ cho Guest), hoàn 100% cọc cho mọi lịch `booked` bị ảnh hưởng và khóa đặt mới cho tới khi mở lại `available`. | [`charger_service.py`](../backend/app/services/charger_service.py), [`routers/admin.py`](../backend/app/routers/admin.py) |

---

## 3. Ma trận truy vết (Traceability Matrix)

| Use Case / Biên (`AGENTS.md`) | User Stories | Trạng thái cài đặt |
| --- | --- | --- |
| `UC-01` (Tài khoản & Ví) | `US-01`, `US-02`, `US-03` | Đã cài đặt BE + FE |
| `UC-02` (Bản đồ & Tìm kiếm) | `US-04`, `US-05` | Đã cài đặt BE + FE |
| `UC-03` (Đặt trước & Đặt cọc) | `US-06` | Đã cài đặt BE + FE |
| `UC-04` (Hủy lịch & Hoàn cọc) | `US-07` | Đã cài đặt BE + FE |
| `UC-05` (Bắt đầu sạc) & `EB-01`, `EB-04`, `EB-07` | `US-08`, `US-09`, `US-10` | Đã cài đặt BE + FE |
| `UC-06` (Kết thúc & Thanh toán) & `EB-05` | `US-11` | Đã cài đặt BE + FE |
| `UC-07` (Ngắt phiên chạm lịch sau), `UC-08` (Quá giờ) & `EB-02`, `EB-03`, `EB-06` | `US-11`, `US-12` | Đã cài đặt BE (`ticker.py`) + FE polling |
| `UC-09` (Quản trị & Offline) & `EB-08` | `US-13`, `US-14`, `US-15` | Đã cài đặt BE + FE |
