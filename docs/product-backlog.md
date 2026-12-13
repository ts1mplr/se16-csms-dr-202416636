# Product Backlog — CSMS (Hệ thống Quản lý Trạm Sạc Xe Điện — Giả lập)

> Tài liệu này đặc tả **Product Backlog** tổng thể của hệ thống **CSMS** (Dòng 3 checklist), tổ chức theo **5 Epics** và **16 Product Backlog Items (PBI-001 → PBI-016)**, ánh xạ trực tiếp tới 9 Use Case (`UC-01` → `UC-09`) và 8 Edge Case (`EB-01` → `EB-08`) trong [`AGENTS.md`](../AGENTS.md) cũng như 26 task (92 Story Points) trong [`docs/sprint-backlogs.md`](./sprint-backlogs.md).

---

## 1. Tổng quan Epics

| Mã Epic | Tên Epic | Mô tả giá trị nghiệp vụ | Số PBI | Tổng SP | Trạng thái |
| --- | --- | --- | :---: | :---: | --- |
| **EP-01** | Nền tảng dữ liệu & Xác thực | Schema PostgreSQL 6 bảng, seed 14 trạm/36 trụ, đăng ký/đăng nhập Argon2 + JWT, phân quyền 3 vai trò | 4 | 18 | ✅ Hoàn thành |
| **EP-02** | Bản đồ & Tìm kiếm trạm sạc | Bản đồ Leaflet, tìm kiếm địa chỉ tiếng Việt không dấu, xem chi tiết trụ & lịch đặt | 2 | 10 | ✅ Hoàn thành |
| **EP-03** | Ví giả lập & Đặt trước chỗ | Nạp tiền VND, đặt khung giờ kèm tính/trừ cọc, hủy lịch hoàn cọc 100% / 50% | 3 | 12 | ✅ Hoàn thành |
| **EP-04** | Phiên sạc thời gian thực & Ticker | Sạc User App & Khách vãng lai (`X-Guest-Token`), kết thúc sớm, quá giờ, ticker 5s tự ngắt & thu cọc no-show | 5 | 36 | ✅ Hoàn thành |
| **EP-05** | Quản trị & Vận hành Admin | Thống kê doanh thu, CRUD trạm/trụ, chuyển trụ `offline` nguyên tử hoàn tiền 100% | 2 | 16 | ✅ Hoàn thành |
| **Tổng cộng** | | | **16** | **92** | **100% Hoàn thành** |

---

## 2. Danh sách Product Backlog Items (PBI)

### 2.1 Epic EP-01 — Nền tảng dữ liệu & Xác thực

| ID | Tên PBI | User Story tóm tắt | Tiêu chí chấp nhận (Acceptance Criteria) | Ưu tiên | SP | Sprint | Trạng thái |
| --- | --- | --- | --- | :---: | :---: | :---: | --- |
| **PBI-001** | Thiết kế CSDL PostgreSQL 6 bảng | Là hệ thống, cần lưu trữ người dùng, trạm, trụ, đặt chỗ, phiên sạc, thanh toán với `TIMESTAMPTZ` (UTC) và tiền `VND` | Tạo đủ 6 bảng (`users`, `stations`, `chargers`, `reservations`, `sessions`, `payment`), 3 index và ràng buộc `uq_charger_station_code`; retry kết nối DB 10×2s | `P0` | 7 | Sprint 1 | ✅ Done |
| **PBI-002** | Seed dữ liệu khởi tạo idempotent | Là người vận hành, cần dữ liệu mẫu sẵn có ngay khi khởi động | Khởi tạo idempotent tài khoản `admin` (`is_admin=True`, số dư `5.000.000 ₫`) và 14 trạm sạc Hà Nội (36 trụ `available`) | `P0` | 3 | Sprint 1 | ✅ Done |
| **PBI-003** | Đăng ký, Đăng nhập & Đổi mật khẩu (`UC-01`) | Là User, tôi muốn đăng ký/đăng nhập để quản lý ví và đặt chỗ | Hash mật khẩu bằng `pwdlib[argon2]`; phát hành JWT Bearer token; hỗ trợ `/register`, `/login`, `/me`, `/change-password` | `P0` | 6 | Sprint 1 | ✅ Done |
| **PBI-004** | Phân quyền 3 vai trò (`Guest`, `User`, `Admin`) | Là hệ thống, cần tách biệt quyền truy cập giữa khách vãng lai, user và admin | `get_optional_user` cho khách vãng lai, `get_current_user` cho User, `get_current_admin` kiểm tra `is_admin` (trả `403` nếu không phải admin) | `P0` | 2 | Sprint 1 | ✅ Done |

### 2.2 Epic EP-02 — Bản đồ & Tìm kiếm trạm sạc

| ID | Tên PBI | User Story tóm tắt | Tiêu chí chấp nhận (Acceptance Criteria) | Ưu tiên | SP | Sprint | Trạng thái |
| --- | --- | --- | --- | :---: | :---: | :---: | --- |
| **PBI-005** | Bản đồ Leaflet & Tìm kiếm địa chỉ (`UC-02`) | Là User/Guest, tôi muốn xem trạm sạc trên bản đồ và tìm theo địa chỉ tiếng Việt | Màn hình mặc định `/` hiển thị bản đồ Leaflet với marker `(lat, lon)`; tìm kiếm hỗ trợ tiếng Việt bỏ dấu (`NFD` + `đ → d`) và focus tới trạm | `P1` | 6 | Sprint 1 | ✅ Done |
| **PBI-006** | Xem chi tiết trạm & trạng thái trụ (`UC-02`) | Là User/Guest, tôi muốn xem đơn giá/giờ, trạng thái từng trụ và lịch đặt | `GET /api/stations/{id}` trả `price_per_hour`, danh sách trụ (`available`/`charging`/`offline`), lịch `booked` hiện tại/sắp tới và phiên đang chạy | `P1` | 4 | Sprint 1 | ✅ Done |

### 2.3 Epic EP-03 — Ví giả lập & Đặt trước chỗ

| ID | Tên PBI | User Story tóm tắt | Tiêu chí chấp nhận (Acceptance Criteria) | Ưu tiên | SP | Sprint | Trạng thái |
| --- | --- | --- | --- | :---: | :---: | :---: | --- |
| **PBI-007** | Nạp tiền ví giả lập & Lịch sử thanh toán (`UC-01`) | Là User, tôi muốn nạp tiền VND vào ví để đặt cọc và thanh toán phiên sạc | `POST /api/wallet/topup` cộng trực tiếp số tiền `> 0` vào `users.balance` trong transaction; `GET /api/wallet/payments` liệt kê lịch sử thanh toán | `P0` | 2 | Sprint 1 | ✅ Done |
| **PBI-008** | Đặt trước khung giờ & Trừ tiền cọc (`UC-03`, `EB-07`) | Là User, tôi muốn đặt trước trụ sạc trong khung giờ mong muốn | Validate trụ không `offline`, thời lượng `15 phút – 24 giờ`, đặt trước `>= 1 giờ`, không trùng lịch `booked` (khóa `SELECT ... FOR UPDATE` trên `chargers`); trừ ngay `deposit_amount = ROUND(hours * price_per_hour, 2)` | `P0` | 6 | Sprint 1 | ✅ Done |
| **PBI-009** | Hủy lịch đặt & Hoàn cọc theo mốc thời gian (`UC-04`) | Là User, tôi muốn hủy lịch đặt và nhận lại tiền cọc đúng quy định | Hủy trước `start_time >= 1 giờ` hoàn **100%** cọc; hủy trước `< 1 giờ` hoàn **50%** cọc; cập nhật `status='closed'` và đồng bộ trạng thái trụ | `P0` | 4 | Sprint 1 | ✅ Done |

### 2.4 Epic EP-04 — Phiên sạc thời gian thực & Ticker

| ID | Tên PBI | User Story tóm tắt | Tiêu chí chấp nhận (Acceptance Criteria) | Ưu tiên | SP | Sprint | Trạng thái |
| --- | --- | --- | --- | :---: | :---: | :---: | --- |
| **PBI-010** | Bắt đầu phiên sạc User App (`UC-05`, `EB-04`) | Là User, tôi muốn bắt đầu sạc theo lịch đặt hoặc sạc trực tiếp khi trụ rảnh | Chặn trụ `offline`; nếu đang trong giờ `reservation` chỉ chủ lịch được sạc (hỗ trợ đến muộn `EB-04`); nếu sạc trực tiếp yêu cầu số dư tối thiểu đủ 1 giờ sạc | `P0` | 8 | Sprint 2 | ✅ Done |
| **PBI-011** | Bắt đầu & Dừng phiên cho Khách vãng lai (`UC-05`, `UC-06`, `EB-01`) | Là Khách vãng lai, tôi muốn sạc mà không cần đăng nhập | Chặn nếu còn `< 15 phút` tới `next_res.start_time` (`EB-01`); cấp `guest_token` HMAC-SHA256 stateless; chỉ cho dừng phiên khi gửi đúng `X-Guest-Token`; ghi nhận `payment` với `user_id = NULL` | `P0` | 8 | Sprint 2 | ✅ Done |
| **PBI-012** | Kết thúc phiên sạc chủ động & Đối soát (`UC-06`, `EB-05`) | Là người đang sạc, tôi muốn dừng sạc bất kỳ lúc nào và thanh toán đúng thời gian thực tế | Kết thúc sớm trong giờ đặt (`EB-05`): `actual_paid = MIN(total, deposit)`, hoàn phần cọc dư vào ví, đóng `reservation`, trả trụ `available` ngay; sạc không lịch: trừ ví & ghi `payment` | `P0` | 6 | Sprint 2 | ✅ Done |
| **PBI-013** | Sạc quá giờ đặt trước (`UC-08`, `EB-06`) | Là User đang sạc theo lịch, tôi không bị ngắt đột ngột tại `res.end_time` nếu trụ chưa tới lượt đặt sau | Tiếp tục sạc sau `res.end_time`; chỉ ngắt khi chạm đúng `next_res.start_time`; tính phần vượt cọc `extra_amount = MAX(0, total - deposit)` trừ vào ví | `P1` | 5 | Sprint 2 | ✅ Done |
| **PBI-014** | Background Ticker thời gian thực (`UC-07`, `EB-02`, `EB-03`) | Là hệ thống, cần tự động xử lý các mốc thời gian mỗi 5 giây | Tự ngắt phiên khi chạm `next_res.start_time` (`EB-02`); tự ngắt phiên vượt 2 giờ; thu 100% cọc lịch no-show quá `end_time` (`EB-03`); đồng bộ trạng thái trụ theo thứ tự khóa `Charger -> ChargingSession` | `P0` | 9 | Sprint 2 | ✅ Done |

### 2.5 Epic EP-05 — Quản trị & Vận hành Admin

| ID | Tên PBI | User Story tóm tắt | Tiêu chí chấp nhận (Acceptance Criteria) | Ưu tiên | SP | Sprint | Trạng thái |
| --- | --- | --- | --- | :---: | :---: | :---: | --- |
| **PBI-015** | Chuyển trụ sang `offline` nguyên tử (`UC-09`, `EB-08`) | Là Admin, tôi muốn tắt trụ bảo trì mà không làm khách hàng chịu thiệt | Trong **1 transaction**: ngắt phiên `charging` (hoàn 100% cho User / miễn phí `0 ₫` cho Guest), hoàn 100% cọc cho mọi `reservation` `booked` bị ảnh hưởng, chuyển trụ `offline` và khóa đặt/sạc mới | `P0` | 8 | Sprint 2 | ✅ Done |
| **PBI-016** | Dashboard Admin & CRUD Trạm/Trụ (`UC-09`) | Là Admin, tôi muốn quản lý trạm, trụ và theo dõi thống kê doanh thu, phiên sạc, đặt chỗ | `GET /api/admin/overview` thống kê trạm/trụ/doanh thu/hoàn tiền; CRUD trạm & trụ (chặn xóa nếu đã có dữ liệu phiên/đặt chỗ); trang `/admin` hiển thị đầy đủ trên Frontend | `P1` | 8 | Sprint 2 | ✅ Done |

---

## 3. Yêu cầu phi chức năng (Non-Functional Requirements)

| Mã NFR | Hạng mục | Tiêu chí áp dụng trong CSMS |
| --- | --- | --- |
| **NFR-01** | An toàn giao dịch & Chống Race Condition | Khóa bi quan `SELECT ... FOR UPDATE` trên `chargers` (và theo thứ tự `Charger → ChargingSession`) cho mọi thao tác đặt chỗ, bắt đầu/kết thúc phiên và chuyển `offline`. |
| **NFR-02** | Bảo mật xác thực | Mật khẩu hash bằng Argon2 (`pwdlib`); User dùng JWT Bearer token; Guest dùng HMAC-SHA256 stateless token (`X-Guest-Token`). |
| **NFR-03** | Chuẩn hóa tiền tệ & Thời gian | Toàn bộ tiền tệ dùng đơn vị `VND` (`NUMERIC(12,2)` / `Decimal` làm tròn 2 chữ số), không dùng `kWh`. Mọi mốc thời gian lưu `TIMESTAMPTZ` (UTC). |
| **NFR-04** | Khả năng triển khai | Đóng gói đồng bộ qua `compose.yaml` gồm 3 service (`db`, `backend`, `frontend`), hỗ trợ kiểm tra cục bộ qua `Makefile` và `scripts/build.ps1`. |

---

## 4. Liên kết truy vết

- **Đặc tả gốc:** [`AGENTS.md`](../AGENTS.md)
- **Kế hoạch phân rã Sprint:** [`docs/sprint-backlogs.md`](./sprint-backlogs.md)
- **Tài liệu API:** [`docs/api-reference.md`](./api-reference.md)
- **Kiểm thử tổng quan:** [`docs/test-overview.md`](./test-overview.md)
