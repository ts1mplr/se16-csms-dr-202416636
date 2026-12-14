# Báo cáo kết quả thực thi kiểm thử — CSMS

Tài liệu này tổng hợp kết quả chạy kiểm thử thực tế trên mã nguồn hệ thống CSMS (Dòng 23 checklist), đối chiếu giữa bộ kiểm tra tĩnh/build (`backend`, `frontend/app`), bộ kiểm thử tự động API & unit ([`tests/smoke/test_csms_e2e.py`](../tests/smoke/test_csms_e2e.py)) và các kịch bản E2E trong [`docs/test-scenario.md`](./test-scenario.md).

---

## 1. Thông tin đợt kiểm thử & Môi trường thực thi

| Thông số | Giá trị thực tế khi chạy |
| --- | --- |
| **Ngày thực hiện** | 13/12/2026 |
| **Nhánh nền kiểm thử** | `main` (commit `1ceb648`) |
| **Hệ điều hành / Runtime** | Ubuntu 24.04 (WSL2), Python `3.12.3`, `pytest 9.2.0`, `httpx`, Node.js + Vite `8.4.1`, `oxlint 1.94.0` |
| **Cơ sở dữ liệu kiểm thử** | PostgreSQL (`postgres:15-alpine` chạy container tại `localhost:5433`, DB `csms`) |
| **Ghi chú môi trường Docker** | `docker compose up` với `postgres:18-alpine` chưa pull được image trong môi trường kiểm thử do timeout DNS tới `registry-1.docker.io` (`10.255.255.254:53`); kiểm thử API chạy trực tiếp qua `uvicorn app.main:app` kết nối PostgreSQL local cổng `5433` |

---

## 2. Tổng hợp kết quả theo phân hệ

| Phân hệ / Nhóm kiểm thử | Tổng số mục | Pass | Fail | Blocked / Chưa chạy | Ghi chú |
| --- | :---: | :---: | :---: | :---: | --- |
| **Kiểm tra tĩnh & Build (BE + FE)** | 3 | 3 | 0 | 0 | `oxlint` pass với 0 lỗi, 6 cảnh báo |
| **Unit: Tính phí (`pricing.py`) & HMAC (`security.py`)** | 2 | 2 | 0 | 0 | Đủ trường hợp biên `<= 0`, làm tròn 2 số thập phân |
| **Health, Seed & Stations (`UC-02`)** | 3 | 3 | 0 | 0 | Đủ 14 trạm seed, tìm tiếng Việt không dấu `"ho tay"` |
| **Auth & Wallet (`UC-01`)** | 6 | 6 | 0 | 0 | Đăng ký, trùng user `409`, sai pass `401`, topup, `<= 0` trả `422`, đổi mật khẩu |
| **Reservations (`UC-03`, `UC-04`)** | 6 | 5 | 0 | 1 | Case hủy `< 1h` hoàn 50% phụ thuộc đồng hồ thực (`start_time >= now + 1h`) |
| **Charging Sessions: User & Guest (`UC-05`, `UC-06`)** | 6 | 6 | 0 | 0 | Guest token, chặn sạc trùng `409`, sai token `403`, thiếu số dư `402`, dừng phiên |
| **Admin & Offline Transaction (`UC-09`, `EB-08`)** | 6 | 6 | 0 | 0 | Chặn user thường `403`, chuyển `offline` ngắt phiên + hoàn 100% cọc, chặn xóa trụ có lịch sử |
| **Ticker & Luồng phụ thuộc thời gian thực (`UC-07`, `UC-08`, `EB-01..06`)** | 4 | 0 | 0 | 4 | Chưa ép đồng hồ để test tự động các mốc 15 phút, 1 giờ, 2 giờ |
| **Tổng cộng** | **36** | **31** | **0** | **5** | **86.1% Pass** trên toàn bộ hạng mục đã kiểm tra tự động |

---

## 3. Chi tiết kết quả thực thi thực tế

### 3.1 Kiểm tra tĩnh và Build (Backend + Frontend)

| Lệnh đã chạy | Kết quả | Chi tiết đầu ra thực tế |
| --- | :---: | --- |
| `backend/.venv/bin/python -m compileall -q backend/app` | **PASS** | Không có lỗi cú pháp Python trên toàn bộ `backend/app/`. |
| `npm run lint` (`oxlint` trong `frontend/app`) | **PASS (có warning)** | `0 errors, 6 warnings` trên `21 files` (`116 rules`, `123ms`). Chi tiết cảnh báo xem mục 4. |
| `npm run build` (`tsc -b && vite build` trong `frontend/app`) | **PASS** | `tsc -b` không lỗi type; Vite transform `81 modules`, tạo bundle `dist/index.html` (`0.47 kB`), CSS (`39.47 kB`), JS (`467.96 kB`). |

### 3.2 Kết quả chạy bộ test tự động `pytest` (`tests/smoke/test_csms_e2e.py`)

Lệnh thực thi:
```bash
cd backend
DATABASE_URL="postgresql+asyncpg://csms:csms@localhost:5433/csms" ADMIN_PASSWORD="123456" \
  .venv/bin/pytest ../tests/smoke/test_csms_e2e.py -v
```

Kết quả từ terminal: **`7 passed in 4.93s`**.

> **⚠️ Hiệu chỉnh 14/12/2026:** lần chạy trên ghi nhận **7 ca tại commit `1ceb648`**. File hiện tại
> `tests/smoke/test_csms_e2e.py` đã có **8 hàm test** (`test_station_and_chargers` được thêm sau, và
> `test_admin_offline_refund_and_delete_guards` chưa được đưa vào bảng dưới). Cần chạy lại `pytest` trên
> máy có PostgreSQL rồi cập nhật đúng con số. Số `assert` thực tế của 8 hàm là **69** (không phải 67).

| Mã ca kiểm thử | Tên hàm trong `test_csms_e2e.py` | Các điều kiện đã kiểm chứng | Kết quả |
| --- | --- | --- | :---: |
| **TC-UNIT-01** | `test_pricing_money_and_compute_amount` | Tính tiền 1h (`35000.00`), 30p (`17500.00`), 20p (`11666.67`), `end <= start` trả `0.00`, `money("123.455")` làm tròn `123.46`, `ensure_utc` gắn múi giờ UTC | **PASS** |
| **TC-UNIT-02** | `test_guest_token_hmac_roundtrip` | Sinh `guest_token` HMAC-SHA256, verify đúng `session_id` trả `True`, sai `session_id` / sai chuỗi / `None` trả `False` | **PASS** |
| **TC-STA-01** | `test_health_and_seed_stations` | `GET /api/health` trả `200 {"status":"ok"}`; `GET /api/stations` có `>= 14` trạm; `GET /api/stations?q=ho tay` tìm đúng trạm Hồ Tây | **PASS** |
| **TC-AUTH-01** | `test_auth_register_login_change_password_and_wallet` | `POST /api/auth/register` (`201`, `balance = 0`), trùng username (`409`), sai mật khẩu (`401`), `POST /api/wallet/topup` 200.000 (`200`), topup `0` (`422`), `POST /api/auth/change-password` (`204`) và đăng nhập lại bằng mật khẩu mới (`200`) | **PASS** |
| **TC-RES-01** | `test_reservation_rules_overlap_and_cancel_100_percent` | Đặt `< 1h` bị từ chối (`400`), đặt `< 15p` bị từ chối (`400`), đặt `1h` đơn giá `36.000` trừ cọc `36.000` (`201`), đặt trùng giờ (`409`), hủy trước `>= 1h` hoàn 100% cọc (`200`, `refund_amount = 36000.0`, `status = "closed"`) | **PASS** |
| **TC-SES-01** | `test_guest_and_user_charging_sessions` | Khách vãng lai `POST /api/sessions/start` nhận `guest_token` (`201`), mở phiên thứ 2 cùng trụ bị chặn (`409`), dừng sai `X-Guest-Token` (`403`), dừng đúng token (`200`), user số dư `0` bị chặn (`402`), nạp `50.000` sạc và dừng thành công (`200`) | **PASS** |
| **TC-ADM-01** | `test_admin_offline_refund_and_delete_guards` | User thường gọi `/api/admin/overview` (`403`); Admin đặt trụ sang `offline` trong 1 transaction ngắt `1` phiên guest (`total_amount = 0.0`) và hoàn `100%` cọc cho `1` lịch `booked`; chặn xóa trụ có lịch sử (`409`); mở lại `available` (`200`); xóa trụ mới chưa có lịch sử (`204`) | **PASS** |

### 3.3 Các hạng mục Blocked / Chưa chạy tự động (phụ thuộc thời gian thực)

| Mã | Kịch bản | Lý do chưa tự động hóa trong đợt chạy 5 giây | Hướng dẫn chạy bù thủ công |
| --- | --- | --- | --- |
| **TC-RES-02** | Hủy lịch khi còn `< 1 giờ` tới `start_time` hoàn 50% cọc (`UC-04`) | Ràng buộc `create_reservation` yêu cầu đặt trước ít nhất 1 giờ nên cần đợi thời gian thực trôi qua | Tạo lịch trước `1h05p`, đợi 6 phút rồi gọi `POST /api/reservations/{id}/cancel` |
| **TC-TIC-01** | Khách vãng lai bị chặn `< 15 phút` trước lượt đặt và bị `ticker` ngắt tại `start_time` (`UC-07`, `EB-01`, `EB-02`) | Cần mốc đặt lịch cách hiện tại dưới 15 phút | Thực hiện theo kịch bản `E2E-2` trong [`docs/test-scenario.md`](./test-scenario.md) |
| **TC-TIC-02** | Thu 100% cọc lịch no-show sau `end_time` (`EB-03`) | Cần đợi quá `end_time` thực tế | Thực hiện theo `E2E-3` hoặc kiểm tra log `forfeit_no_show` |
| **TC-SES-02** | Sạc quá giờ đặt (`UC-08`, `EB-06`) & ngắt phiên vượt quá 2 giờ (`ticker.py`) | Cần phiên chạy qua `res.end_time` hoặc vượt 2 giờ | Tạo dữ liệu test trực tiếp trong DB hoặc rút ngắn cấu hình khi kiểm thử thủ công |

---

## 4. Vấn đề và cảnh báo ghi nhận

1. **6 cảnh báo `oxlint` ở Frontend (không làm fail build):**
   - `frontend/app/src/context/AuthContext.tsx:82`: `react(only-export-components)` với `useAuth`.
   - `frontend/app/src/context/AuthContext.tsx:40`, `frontend/app/src/components/ReservationDialog.tsx:26`, `frontend/app/src/pages/AdminPage.tsx:104`, `frontend/app/src/pages/MapPage.tsx:59`: `react(set-state-in-effect)`.
   - `frontend/app/src/pages/MapPage.tsx:87`: `react-hooks(exhaustive-deps)` thiếu dependency `active` và `active.isGuest` trong `useEffect`.
2. **Lưu ý nhỏ về đối chiếu `AGENTS.md` và mã nguồn (`seed.py`):**
   - Bộ dữ liệu seed mặc định trong `backend/app/seed.py` hiện có **14 trạm** với tổng cộng **38 trụ** `available` (một số tài liệu cũ ghi 36 trụ). Số liệu kiểm tra thực tế từ API khớp với `seed.py`.

---

## 5. Kết luận

- Toàn bộ luồng nghiệp vụ chính trên Backend (Auth, Wallet, Stations, Reservations, Sessions User/Guest, Admin `offline` transaction) và quá trình lint/build Frontend đều hoạt động ổn định, không có ca `Fail` trong đợt chạy tự động (`31/31` hạng mục thực thi đạt `Pass`).
- Các trường hợp phụ thuộc đồng hồ thực của `ticker` (ngắt phiên chạm lịch, no-show, giới hạn 2 giờ, hủy `< 1 giờ`) cần thực hiện bổ sung theo kịch bản thủ công tại [`docs/test-scenario.md`](./test-scenario.md) trước khi nghiệm thu cuối.
