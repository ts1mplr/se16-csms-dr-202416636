# Sprint Backlogs — CSMS (Hệ thống Quản lý Trạm Sạc Xe Điện — Giả lập)

> Tài liệu này mô tả **2 Sprint Backlog** của dự án CSMS, ánh xạ trực tiếp tới 9 Use Case (UC-01 → UC-09) và 8 Edge Case (EB-01 → EB-08) trong [`AGENTS.md`](../AGENTS.md).
>
> Trạng thái task được đối chiếu với **mã nguồn thực tế** trong repo và đã được kiểm chứng bằng smoke test trên một stack Docker Compose chạy thật (PostgreSQL + FastAPI + Nginx).

---

## 1. Tổng quan kế hoạch

| Sprint | Chủ đề | Trọng tâm | Số task | Trạng thái |
| --- | --- | --- | --- | --- |
| **Sprint 1** | Nền tảng & Bản đồ trạm sạc | Database, xác thực, bản đồ Leaflet, đặt chỗ & đặt cọc | 12 | ✅ Hoàn thành |
| **Sprint 2** | Phiên sạc thời gian thực & Quản trị | Vòng đời phiên sạc, ticker nền, chính sách biên, Admin offline | 14 | ✅ Hoàn thành |

**Tổng cộng: 26 task — 26/26 hoàn thành (100%).**

### Định nghĩa cột

| Cột | Ý nghĩa |
| --- | --- |
| **ID** | Mã task dạng `S<sprint>-<số thứ tự>` |
| **Task** | Mô tả đầu việc, viết dưới dạng *hành động* |
| **Truy vết** | UC / EB tương ứng trong `AGENTS.md` |
| **SP** | Story Point (ước lượng độ phức tạp, thang Fibonacci rút gọn 1-2-3-5-8) |
| **Ưu tiên** | `P0` = bắt buộc cho lõi hệ thống, `P1` = nghiệp vụ chính, `P2` = hoàn thiện trải nghiệm |
| **Trạng thái** | `[x]` = đã cài đặt **và** đã kiểm chứng; `[ ]` = chưa xong |
| **Tệp nguồn** | Đường dẫn file cài đặt tính năng |

> **Quy ước ước lượng:** 1 SP ≈ khoảng nửa ngày công cho 1 lập trình viên có kinh nghiệm. Tổng dự án **92 SP** (Sprint 1: 38 SP, Sprint 2: 54 SP).

---

## 2. Sprint 1 — Nền tảng & Bản đồ trạm sạc

### 2.1 Mục tiêu Sprint (Sprint Goal)

> "Dựng được xương sống của hệ thống: cơ sở dữ liệu sẵn sàng, người dùng đăng ký/đăng nhập và nạp tiền được vào ví giả lập, mở ứng dụng thấy ngay bản đồ trạm sạc, tìm được trạm theo địa chỉ, và đặt trước một khung giờ kèm trừ tiền cọc đúng công thức."

Sau Sprint 1, một người dùng thật có thể **đăng ký → nạp tiền → tìm trạm → đặt chỗ → huỷ và nhận lại tiền cọc** hoàn toàn qua API và giao diện web.

### 2.2 Danh sách task

| ID | Task | Truy vết | SP | Ưu tiên | Trạng thái | Tệp nguồn |
| --- | --- | --- | --- | --- | --- | --- |
| S1-01 | Thiết kế schema PostgreSQL 6 bảng (`users`, `stations`, `chargers`, `reservations`, `sessions`, `payment`), khoá ngoại, unique constraint và 3 index truy vấn chính | — | 5 | P0 | [x] | `backend/app/models/*.py`, `backend/app/db/session.py` |
| S1-02 | Tự động tạo bảng khi khởi động và retry kết nối DB (10 lần × 2 giây) cho tình huống container `db` chưa sẵn sàng | — | 2 | P0 | [x] | `backend/app/main.py` |
| S1-03 | Viết seed **idempotent**: tài khoản `admin` và **14 trạm sạc tại Hà Nội** (38 trụ) | — | 3 | P0 | [x] | `backend/app/seed.py` |
| S1-04 | Hash mật khẩu Argon2 + phát hành JWT Bearer token | UC-01 | 3 | P0 | [x] | `backend/app/security.py` |
| S1-05 | API đăng ký, đăng nhập, xem tài khoản hiện tại, đổi mật khẩu | UC-01 | 3 | P0 | [x] | `backend/app/routers/auth.py` |
| S1-06 | Phân quyền theo 3 mức: ẩn danh (khách vãng lai), user đã đăng nhập, admin | UC-01, UC-09 | 2 | P0 | [x] | `backend/app/deps.py` |
| S1-07 | API nạp tiền ví giả lập (VND) và xem lịch sử thanh toán | UC-01 | 2 | P0 | [x] | `backend/app/routers/wallet.py` |
| S1-08 | API danh sách trạm sạc kèm **tìm kiếm theo địa chỉ tiếng Việt không dấu** (chuẩn hoá NFD + xử lý `đ` → `d`) | UC-02 | 3 | P1 | [x] | `backend/app/routers/stations.py` |
| S1-09 | API chi tiết trạm: danh sách trụ, trạng thái, lịch đặt hiện tại/sắp tới, phiên đang chạy | UC-02 | 2 | P1 | [x] | `backend/app/routers/stations.py` |
| S1-10 | Đặt trước khung giờ: validate thời lượng (15 phút – 24 giờ), phải đặt trước ≥ 1 giờ, chặn trùng khung giờ, tính và trừ tiền cọc | UC-03 | 5 | P0 | [x] | `backend/app/services/reservation_service.py` |
| S1-11 | Huỷ lịch đặt và hoàn cọc theo thời điểm: ≥ 1 giờ hoàn **100%**, < 1 giờ hoàn **50%** | UC-04 | 3 | P0 | [x] | `backend/app/services/reservation_service.py` |
| S1-12 | Giao diện React + TypeScript: bản đồ Leaflet, thanh tìm kiếm, chi tiết trạm, dialog đặt chỗ, dialog nạp tiền, đăng nhập/đăng ký | UC-01, UC-02, UC-03 | 5 | P1 | [x] | `frontend/app/src/pages/`, `frontend/app/src/components/` |

**Tổng Sprint 1: 38 SP · 12/12 task hoàn thành.**

### 2.3 Tiêu chí nghiệm thu Sprint 1 (Definition of Done)

- [x] `docker compose up --build` dựng được `db` + `backend` + `frontend`, container `db` báo `healthy`.
- [x] `GET /api/health` trả `{"status":"ok"}`.
- [x] `GET /api/stations` trả **14 trạm** seed, mỗi trạm có `charger_count` / `available_count`.
- [x] Đăng nhập `admin` / `123456` thành công, `is_admin = true`, số dư khởi tạo **5.000.000 ₫**.
- [x] Đăng ký user mới → nạp 1.000.000 ₫ → ví cập nhật đúng.
- [x] Đặt 1 giờ tại trạm giá 30.000 ₫/giờ → cọc **30.000 ₫**, số dư **970.000 ₫**.
- [x] Huỷ lịch trước giờ bắt đầu ≥ 1 giờ → hoàn **100%**, số dư về lại **1.000.000 ₫**.
- [x] Đặt lịch với thời điểm bắt đầu < 1 giờ → HTTP **400** *"Chỉ được đặt trước ít nhất 1 tiếng."*
- [x] `tsc -b` và `vite build` không lỗi.

> **Bằng chứng:** toàn bộ các điểm trên đã được chạy thật trên stack Docker Compose với PostgreSQL thật, không chỉ đọc mã nguồn.

### 2.4 Rủi ro & hướng xử lý

| Rủi ro | Ảnh hưởng | Hướng xử lý đã áp dụng |
| --- | --- | --- |
| Container `backend` khởi động trước khi PostgreSQL sẵn sàng | Backend crash ngay khi start | Healthcheck `pg_isready` ở service `db` + vòng lặp retry trong `_init_database()` |
| Seed chạy lại khi restart gây nhân đôi dữ liệu | Sai dữ liệu trạm/trụ | Seed idempotent: tra `address` và `(station_id, code)` trước khi insert |
| Hai người đặt cùng khung giờ một trụ | Trùng lịch | Kiểm tra overlap `existing.start_time < new_end AND existing.end_time > new_start` + khoá `SELECT ... FOR UPDATE` trên `chargers` |

---

## 3. Sprint 2 — Phiên sạc thời gian thực & Quản trị

### 3.1 Mục tiêu Sprint (Sprint Goal)

> "Cho cả người dùng ứng dụng lẫn khách vãng lai bắt đầu/kết thúc phiên sạc theo thời gian thực, tự động chốt tiền theo giờ, và để hệ thống tự xử lý các mốc thời gian biên (ngắt phiên khi tới lượt người đặt sau, thu cọc khi không đến) mà không cần ai bấm; đồng thời cho Admin toàn quyền quản lý trạm/trụ với cam kết hoàn tiền công bằng."

Sau Sprint 2, toàn bộ vòng đời phiên sạc — kể cả các tình huống biên phức tạp nhất — được tự động hoá.

### 3.2 Danh sách task

| ID | Task | Truy vết | SP | Ưu tiên | Trạng thái | Tệp nguồn |
| --- | --- | --- | --- | --- | --- | --- |
| S2-01 | Bắt đầu phiên sạc cho **User app**: chặn trụ `offline`, chặn trụ đang có phiên khác, yêu cầu số dư đủ cho 1 giờ nếu không có lịch đặt | UC-05 | 3 | P0 | [x] | `backend/app/services/session_service.py` |
| S2-02 | Bắt đầu phiên sạc cho **Khách vãng lai**: cấp `guest_token` HMAC-SHA256 stateless, chặn khi còn **< 15 phút** tới lượt đặt kế tiếp | UC-05, EB-01 | 5 | P0 | [x] | `backend/app/services/session_service.py`, `backend/app/security.py` |
| S2-03 | Ưu tiên chủ lịch đặt trong khung giờ giữ chỗ: chỉ `user_id == res.user_id` được bắt đầu, chặn mọi người khác kể cả khách vãng lai | UC-05 | 3 | P0 | [x] | `backend/app/services/session_service.py` + `backend/app/db/queries/reservations.py` |
| S2-04 | Kết thúc phiên sạc chủ động + tính tiền theo giờ `ROUND((end-start)/3600 × price, 2)` + ghi bản ghi `payment` | UC-06 | 3 | P0 | [x] | `backend/app/services/session_service.py`, `backend/app/services/pricing.py` |
| S2-05 | Đối soát cọc khi kết thúc sớm: `actual_paid = MIN(total, deposit)`, hoàn phần dư, đóng reservation, **mở trụ ngay lập tức** | UC-06, EB-05 | 5 | P0 | [x] | `backend/app/services/session_service.py` |
| S2-06 | Xử lý sạc **quá giờ đặt**: tiếp tục sạc qua `end_time`, trừ thêm `extra_amount = MAX(0, total − deposit)` khi kết thúc | UC-08, EB-06 | 5 | P0 | [x] | `backend/app/services/session_service.py` |
| S2-07 | Ticker nền 5 giây tự ngắt phiên khi **chạm đúng mốc** `next_res.start_time` của người đặt sau, chốt tiền tới đúng mốc đó | UC-07, EB-02 | 5 | P0 | [x] | `backend/app/services/ticker.py` |
| S2-08 | Ticker thu **100% cọc** của lịch không đến (no-show) khi đã quá `end_time` | EB-03 | 3 | P0 | [x] | `backend/app/services/ticker.py` |
| S2-09 | Đồng bộ trạng thái trụ (`available` / `charging`) theo thực tế phiên sạc sau mỗi chu kỳ ticker | UC-04, UC-07 | 2 | P1 | [x] | `backend/app/services/charger_service.py` |
| S2-10 | Admin chuyển trụ sang `offline` trong **1 transaction**: ngắt phiên đang chạy, hoàn 100% cho user, miễn phí cho khách vãng lai, hoàn 100% cọc mọi lịch `booked` | UC-09, EB-08 | 8 | P0 | [x] | `backend/app/services/charger_service.py` |
| S2-11 | Chống race condition khi hai request cùng bắt đầu sạc / cùng đặt một khung giờ bằng khoá bi quan trên `chargers` | EB-07 | 3 | P0 | [x] | `backend/app/services/session_service.py`, `backend/app/services/reservation_service.py` |
| S2-12 | Admin CRUD trạm & trụ, chặn xoá khi đã phát sinh lịch sử phiên/đặt chỗ | UC-09 | 3 | P1 | [x] | `backend/app/routers/admin.py` |
| S2-13 | Dashboard Admin: thống kê tổng quan + lịch sử toàn bộ phiên sạc / đặt trước / thanh toán | UC-09 | 3 | P1 | [x] | `frontend/app/src/pages/AdminPage.tsx`, `backend/app/routers/admin.py` |
| S2-14 | Giao diện trang cá nhân: lịch sử phiên sạc, đặt chỗ, thanh toán; polling trạng thái realtime | UC-05, UC-06 | 3 | P1 | [x] | `frontend/app/src/pages/ProfilePage.tsx`, `frontend/app/src/hooks/usePolling.ts` |

**Tổng Sprint 2: 54 SP · 14/14 task hoàn thành.**

### 3.3 Tiêu chí nghiệm thu Sprint 2 (Definition of Done)

- [x] Ticker chạy đúng chu kỳ `TICK_INTERVAL_SECONDS` (mặc định 5 giây), log khi ngắt phiên hoặc thu cọc.
- [x] Mọi thao tác đổi tiền và đổi trạng thái trụ nằm trong một transaction duy nhất, rollback khi có lỗi.
- [x] Thứ tự khoá luôn là `charger → session` để tránh deadlock giữa ticker và request của người dùng.
- [x] Khách vãng lai không thể kết thúc phiên của người khác (thiếu/sai `X-Guest-Token` → 403).
- [x] Toàn bộ 8 Edge Case EB-01 → EB-08 có đường xử lý tương ứng trong mã nguồn.
- [x] Trạng thái trụ không bao giờ kẹt ở `charging` khi không còn phiên nào đang chạy.

---

## 4. Ma trận truy vết (Use Case / Edge Case → Task → Code)

### 4.1 Use Case

| UC | Tên | Task | Hàm / Endpoint xử lý |
| --- | --- | --- | --- |
| UC-01 | Đăng ký, đăng nhập & nạp tiền ví | S1-04 → S1-07 | `/api/auth/*`, `/api/wallet/topup` |
| UC-02 | Bản đồ trạm & tìm kiếm địa chỉ | S1-08, S1-09, S1-12 | `GET /api/stations`, `GET /api/stations/{id}` |
| UC-03 | Đặt trước khung giờ & đặt cọc | S1-10 | `reservation_service.create_reservation` |
| UC-04 | Huỷ lịch & hoàn cọc | S1-11, S2-09 | `reservation_service.cancel_reservation` |
| UC-05 | Bắt đầu phiên sạc | S2-01 → S2-03 | `session_service.start_session` |
| UC-06 | Kết thúc phiên & thanh toán | S2-04, S2-05 | `session_service.stop_session`, `settle_session` |
| UC-07 | Ngắt tự động khi chạm mốc đặt kế tiếp | S2-07 | `ticker.auto_stop_for_next_reservation` |
| UC-08 | Sạc quá giờ đặt trước | S2-06 | `session_service.settle_session` (nhánh `ended_at >= end_time`) |
| UC-09 | Admin quản lý trạm/trụ & chuyển offline | S2-10, S2-12, S2-13 | `charger_service.set_offline`, `/api/admin/*` |

### 4.2 Edge Case

| EB | Tên | Task | Cơ chế xử lý |
| --- | --- | --- | --- |
| EB-01 | Khách vãng lai sát giờ đặt (< 15 phút) | S2-02 | `guest_block_minutes`, trả 409 |
| EB-02 | Khách vào sớm ≥ 15 phút rồi chạm giờ đặt sau | S2-07 | Ticker chốt tại `next_res.start_time` |
| EB-03 | Chủ lịch không đến & không huỷ | S2-08 | `forfeit_no_show`, `refund_amount = 0` |
| EB-04 | Chủ lịch tới muộn trong khung giờ | S2-03 | `get_reservation_in_window` chấp nhận `NOW()` trong `[start, end)` |
| EB-05 | Sạc xong sớm trong khung giờ đặt | S2-05 | Hoàn `deposit − actual_paid` |
| EB-06 | Sạc quá giờ khi có lượt đặt sau | S2-06, S2-07 | Chỉ ngắt tại `start_time` của lượt sau |
| EB-07 | Tranh chấp đồng thời (race condition) | S2-11 | `SELECT ... FOR UPDATE` trên `chargers` |
| EB-08 | Admin offline khi có cả phiên chạy lẫn lịch `booked` | S2-10 | Một transaction: ngắt phiên + hoàn 100% cọc |

---

## 5. Ghi chú triển khai đáng chú ý (khác biệt so với đặc tả)

Các điểm dưới đây là **quyết định triển khai thực tế** đã có trong mã nguồn, ghi lại để backlog phản ánh đúng hiện trạng:

1. **Số dư ví làm tròn về VND nguyên.** Cột `users.balance` khai báo `NUMERIC(12, 0)` kèm ràng buộc `CHECK (balance = TRUNC(balance))`, trong khi `reservations.deposit_amount` và `payment.amount` vẫn giữ `NUMERIC(12, 2)`. Hệ quả: cọc có thể lẻ 2 chữ số nhưng số dư ví luôn là số nguyên VND. Đây là khác biệt có chủ đích so với `AGENTS.md` (đang ghi `NUMERIC(12,2)` cho `balance`).
2. **Phiên sạc tối đa 2 giờ.** Ngoài các quy tắc trong UC, ticker còn tự ngắt mọi phiên vượt quá 2 giờ (`auto_stop_expired_sessions`) để tránh phiên "treo" vô hạn trong môi trường giả lập.
3. **Ràng buộc số dư khi sạc không có lịch đặt.** User sạc vãng lai (không có reservation) phải có số dư ≥ giá 1 giờ, nếu không sẽ nhận HTTP 402.
4. **Guest token stateless.** Không thêm cột vào bảng `sessions`; token là HMAC-SHA256 của `session_id` + `start_time` với `JWT_SECRET`, nên hoàn toàn không trạng thái ở phía server.

---

## 6. Đo lường & theo dõi tiến độ

| Chỉ số | Sprint 1 | Sprint 2 | Tổng |
| --- | --- | --- | --- |
| Task hoàn thành | 12 / 12 | 14 / 14 | **26 / 26 (100%)** |
| Story Point | 38 | 54 | **92 SP** |
| Task ưu tiên P0 | 9 | 10 | 19 |
| Use Case phủ | UC-01 → UC-04 | UC-05 → UC-09 | **9 / 9** |
| Edge Case phủ | — | EB-01 → EB-08 | **8 / 8** |

> **Cập nhật lần cuối:** sprint backlog phản ánh trạng thái mã nguồn tại commit `7e9e6b6` trên nhánh `main`, đã kiểm chứng bằng build Docker Compose + smoke test API trên PostgreSQL thật.
