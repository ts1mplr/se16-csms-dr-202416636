# Sequence Diagram — CSMS (Hệ thống Quản lý Trạm Sạc Xe Điện — Giả lập)

> Tài liệu này đặc tả chi tiết **8 biểu đồ tuần tự (Sequence Diagram)** cho toàn bộ các luồng nghiệp vụ chính trong hệ thống **CSMS** (Dòng 11 checklist), bám sát mã nguồn thực tế tại `backend/app/routers/`, `backend/app/services/`, `backend/app/deps.py`, `backend/app/security.py` và `frontend/app/src/`.

---

## 1. Tổng hợp danh mục Sequence Diagram

| Mã sơ đồ | Tên luồng nghiệp vụ | Use Case / Edge Case | Thành phần tham gia chính |
| --- | --- | --- | --- |
| **SD-01** | Đăng ký, Đăng nhập (JWT) & Nạp tiền ví | `UC-01` | `LoginPage`/`TopUpDialog` → `auth.py`, `wallet.py` → `security.py` → PostgreSQL |
| **SD-02** | Xem bản đồ & Tìm kiếm trạm sạc | `UC-02` | `MapPage`/`StationMap` → `stations.py` → `station_service.list_station_outputs` → `db/queries/*` → PostgreSQL |
| **SD-03** | Đặt trước khung giờ & Trừ tiền cọc | `UC-03`, `EB-07` | `ReservationDialog` → `reservations.py` → `reservation_service.py` → `pricing.py` |
| **SD-04** | Hủy lịch đặt trước & Hoàn cọc (100% / 50%) | `UC-04` | `ProfilePage` → `reservations.py` → `reservation_service.py` → PostgreSQL |
| **SD-05** | Bắt đầu phiên sạc (User App & Khách vãng lai) | `UC-05`, `EB-01`, `EB-04` | `ChargerCard` → `sessions.py` → `session_service.py` → `security.py` |
| **SD-06** | Kết thúc phiên sạc chủ động & Đối soát | `UC-06`, `EB-05`, `EB-06` | `ChargerCard` → `sessions.py` → `session_service.py` (`settle_session`) |
| **SD-07** | Background Ticker tự ngắt phiên & No-show | `UC-07`, `UC-08`, `EB-02`, `EB-03` | `ticker.py` (`ticker_loop`) → `session_service.py` → PostgreSQL |
| **SD-08** | Admin chuyển trụ sang `offline` nguyên tử | `UC-09`, `EB-08` | `AdminPage` → `admin.py` → `charger_service.py` → `settle_session` |

---

## 2. SD-01 — Đăng ký, Đăng nhập (JWT) & Nạp tiền ví giả lập (`UC-01`)

```mermaid
sequenceDiagram
    autonumber
    actor U as User (Trình duyệt)
    participant FE as LoginPage / TopUpDialog
    participant AUTH as routers/auth.py
    participant WAL as routers/wallet.py
    participant SEC as security.py
    participant DB as PostgreSQL (users)

    rect rgb(239, 246, 255)
        Note over U,DB: Luồng 1: Đăng ký / Đăng nhập
        U->>FE: Nhập username + password
        FE->>AUTH: POST /api/auth/login
        AUTH->>DB: SELECT user WHERE username = ?
        AUTH->>SEC: verify_password(plain, password_hash) [Argon2]
        alt Sai mật khẩu hoặc không tồn tại
            AUTH-->>FE: 401 Sai tên đăng nhập hoặc mật khẩu
            FE-->>U: Hiển thị thông báo lỗi
        else Hợp lệ
            AUTH->>SEC: create_access_token(user_id, is_admin) [JWT]
            AUTH-->>FE: 200 { access_token, user }
            FE-->>U: Lưu token vào AuthContext & chuyển tới /
        end
    end

    rect rgb(240, 253, 244)
        Note over U,DB: Luồng 2: Nạp tiền ví giả lập
        U->>FE: Nhập số tiền VND > 0
        FE->>WAL: POST /api/wallet/topup (+ Bearer token)
        WAL->>DB: SELECT user WHERE id = ? FOR UPDATE
        WAL->>WAL: balance += ROUND(amount, 2)
        WAL->>DB: COMMIT
        WAL-->>FE: 200 UserOut (số dư mới)
        FE-->>U: Cập nhật số dư hiển thị
    end
```

---

## 3. SD-02 — Xem bản đồ & Tìm kiếm trạm sạc (`UC-02`)

```mermaid
sequenceDiagram
    autonumber
    actor G as User / Khách vãng lai
    participant FE as MapPage + StationMap
    participant API as routers/stations.py
    participant DB as PostgreSQL

    G->>FE: Mở trang chủ (/) hoặc nhập từ khóa địa chỉ
    FE->>API: GET /api/stations?q=ho+tay
    API->>DB: SELECT stations ORDER BY id
    API->>API: Chuẩn hóa tiếng Việt không dấu (NFD + đ -> d) & lọc theo q
    API-->>FE: 200 list[StationOut]
    FE->>FE: Render marker Leaflet theo (lat, lon)

    G->>FE: Chọn 1 trạm sạc trên bản đồ / danh sách
    FE->>API: GET /api/stations/{station_id}
    API->>DB: SELECT station + chargers + booked reservations + charging sessions
    API-->>FE: 200 StationDetailOut
    FE-->>G: Hiển thị đơn giá VND/giờ, trạng thái từng trụ & lịch đặt
```

---

## 4. SD-03 — Đặt trước khung giờ & Trừ tiền cọc (`UC-03`, `EB-07`)

```mermaid
sequenceDiagram
    autonumber
    actor U as User App
    participant FE as ReservationDialog
    participant API as routers/reservations.py
    participant SVC as reservation_service.create_reservation
    participant PRC as pricing.py
    participant DB as PostgreSQL

    U->>FE: Chọn trụ, start_time, end_time
    FE->>API: POST /api/reservations (+ Bearer token)
    API->>SVC: create_reservation(db, user_id, charger_id, start, end)

    SVC->>DB: SELECT charger WHERE id = ? FOR UPDATE
    Note over SVC,DB: Khóa hàng trụ sạc để chống Race Condition (EB-07)

    alt Trụ offline hoặc thời gian không hợp lệ (duration < 15m / > 24h / start < now + 1h)
        SVC-->>API: 400 / 409 Lỗi điều kiện đặt chỗ
        API-->>FE: Trả lỗi chi tiết
    else Trùng khung giờ với reservation 'booked' khác
        SVC->>DB: SELECT reservations WHERE status='booked' AND start < new_end AND end > new_start
        SVC-->>API: 409 Khung giờ đã có người đặt trước
    else Hợp lệ
        SVC->>PRC: compute_amount(start, end, station.price_per_hour)
        SVC->>DB: SELECT user WHERE id = ? FOR UPDATE
        alt user.balance < deposit_amount
            SVC-->>API: 402 Số dư ví không đủ đặt cọc
        else Đủ số dư
            SVC->>DB: UPDATE users SET balance = balance - deposit_amount
            SVC->>DB: INSERT reservations (status='booked', refund_amount=0)
            SVC->>DB: COMMIT
            SVC-->>API: ReservationOut
            API-->>FE: 201 Created
        end
    end
```

---

## 5. SD-04 — Hủy lịch đặt trước & Hoàn cọc (`UC-04`)

```mermaid
sequenceDiagram
    autonumber
    actor U as User App
    participant API as POST /api/reservations/{id}/cancel
    participant SVC as reservation_service.cancel_reservation
    participant DB as PostgreSQL

    U->>API: Yêu cầu hủy lịch (+ Bearer token)
    API->>SVC: cancel_reservation(db, reservation_id, user_id)
    SVC->>DB: SELECT reservation WHERE id = ? FOR UPDATE
    SVC->>DB: SELECT charger WHERE id = res.charger_id FOR UPDATE

    alt Không phải chủ lịch hoặc status != 'booked' hoặc now >= res.start_time
        SVC-->>U: 403 / 409 Không thể hủy lịch
    else Hợp lệ để hủy
        SVC->>DB: SELECT user WHERE id = ? FOR UPDATE
        alt (res.start_time - now) >= 1 giờ
            Note over SVC: refund = deposit_amount (Hoàn 100%)
        else (res.start_time - now) < 1 giờ
            Note over SVC: refund = ROUND(deposit_amount * 0.5, 2) (Hoàn 50%)
        end
        SVC->>DB: UPDATE users SET balance = balance + refund
        SVC->>DB: UPDATE reservations SET refund_amount = refund, status = 'closed'
        SVC->>SVC: reconcile_charger_status(charger) -> 'available' (nếu rảnh)
        SVC->>DB: COMMIT
        SVC-->>U: 200 ReservationOut (kèm refund_amount)
    end
```

---

## 6. SD-05 — Bắt đầu phiên sạc User App & Khách vãng lai (`UC-05`, `EB-01`, `EB-04`)

```mermaid
sequenceDiagram
    autonumber
    actor C as User / Khách vãng lai
    participant API as POST /api/sessions/start
    participant DEP as deps.get_optional_user
    participant SVC as session_service.start_session
    participant SEC as security.make_guest_token
    participant DB as PostgreSQL

    C->>API: { charger_id } (+ Bearer token nếu là User)
    API->>DEP: Xác định user (User object hoặc None)
    API->>SVC: start_session(db, charger_id, user)

    SVC->>DB: SELECT charger WHERE id = ? FOR UPDATE
    alt Trụ đang 'offline' hoặc đang 'charging'
        SVC-->>C: 409 Trụ không sẵn sàng
    end

    SVC->>DB: Tìm reservation 'booked' có start_time <= now AND end_time > now
    alt Đang trong khung giờ giữ chỗ (res tồn tại)
        alt user is None hoặc user.id != res.user_id
            SVC-->>C: 403 Trụ đang được giữ cho người đặt trước
        else Đúng chủ reservation (kể cả đến muộn EB-04)
            Note over SVC: Hợp lệ — cho phép bắt đầu sạc
        end
    else Trụ đang rảnh (không có reservation hiện tại)
        alt Khách vãng lai (user is None)
            SVC->>DB: Tìm next_res (status='booked', start_time > now) gần nhất
            alt next_res tồn tại và (next_res.start_time - now) < 15 phút (EB-01)
                SVC-->>C: 409 Trụ sắp có lịch đặt trước (< 15 phút)
            end
        else User App (user is not None)
            SVC->>DB: SELECT user FOR UPDATE
            alt user.balance < station.price_per_hour
                SVC-->>C: 402 Số dư tối thiểu phải đủ 1 giờ sạc
            end
        end
    end

    SVC->>DB: INSERT sessions (status='charging', start_time=now)
    SVC->>DB: UPDATE chargers SET status='charging'
    SVC->>DB: COMMIT
    opt Khách vãng lai (user is None)
        SVC->>SEC: make_guest_token(session.id, session.start_time) [HMAC-SHA256]
    end
    SVC-->>C: 201 SessionOut (+ guest_token nếu là Guest)
```

---

## 7. SD-06 — Kết thúc phiên sạc chủ động & Đối soát (`UC-06`, `EB-05`, `EB-06`)

```mermaid
sequenceDiagram
    autonumber
    actor C as User / Khách vãng lai
    participant API as POST /api/sessions/{id}/stop
    participant SVC as session_service.stop_session
    participant SET as session_service.settle_session
    participant DB as PostgreSQL

    C->>API: Dừng phiên (+ Bearer token hoặc X-Guest-Token)
    API->>SVC: stop_session(db, session_id, user, guest_token)
    SVC->>DB: SELECT charger FOR UPDATE -> SELECT session FOR UPDATE
    Note over SVC,DB: Thứ tự khóa cố định: Charger -> ChargingSession

    SVC->>SVC: Kiểm tra quyền sở hữu (user_id khớp hoặc verify_guest_token)
    SVC->>SET: settle_session(db, charger, session, ended_at=now)
    SET->>DB: Lấy station.price_per_hour & tính total_amount

    alt Khách vãng lai (session.user_id is None)
        SET->>DB: INSERT payment (user_id=NULL, amount=total_amount, paid_at=now)
    else User App (session.user_id is not None)
        SET->>DB: Tìm reservation 'booked' gắn với phiên
        alt Có reservation & kết thúc sớm (now < res.end_time — EB-05)
            Note over SET: actual_paid = MIN(total, deposit); refund = deposit - actual_paid
            SET->>DB: UPDATE users SET balance += refund
            SET->>DB: UPDATE reservations SET refund_amount=refund, status='closed'
            SET->>DB: INSERT payment (amount=actual_paid)
        else Có reservation & sạc quá giờ (now >= res.end_time — EB-06)
            Note over SET: extra = MAX(0, total - deposit)
            SET->>DB: UPDATE users SET balance -= extra
            SET->>DB: UPDATE reservations SET refund_amount=0, status='closed'
            SET->>DB: INSERT payment (amount=total)
        else Sạc trực tiếp không qua reservation
            SET->>DB: UPDATE users SET balance -= total
            SET->>DB: INSERT payment (amount=total)
        end
    end

    SET->>DB: UPDATE sessions SET end_time=now, total_amount=total, status='completed'
    SET->>DB: UPDATE chargers SET status='available'
    SET->>DB: COMMIT
    SET-->>C: 200 SessionOut
```

---

## 8. SD-07 — Background Ticker tự ngắt phiên & No-show (`UC-07`, `UC-08`, `EB-02`, `EB-03`)

```mermaid
sequenceDiagram
    autonumber
    participant TK as ticker_loop (mỗi 5s)
    participant SVC as ticker.run_tick_once
    participant SET as settle_session
    participant DB as PostgreSQL

    loop Mỗi TICK_INTERVAL_SECONDS (mặc định 5s)
        TK->>SVC: run_tick_once(db, now=utcnow())

        rect rgb(254, 243, 199)
            Note over SVC,DB: 1. Ngắt phiên khi chạm start_time lượt đặt kế tiếp (UC-07, EB-02, EB-06)
            SVC->>DB: SELECT sessions WHERE status='charging'
            loop Từng phiên đang chạy
                SVC->>DB: SELECT charger FOR UPDATE -> SELECT session FOR UPDATE
                SVC->>DB: Tìm next_res 'booked' có start_time <= now AND user_id != session.user_id
                opt Tồn tại next_res
                    SVC->>SET: settle_session(ended_at=next_res.start_time)
                end
            end
        end

        rect rgb(239, 246, 255)
            Note over SVC,DB: 2. Ngắt phiên vượt thời lượng tối đa (2 giờ)
            SVC->>SVC: auto_stop_expired_sessions(db, now)
        end

        rect rgb(254, 226, 226)
            Note over SVC,DB: 3. Thu 100% cọc lịch No-show (EB-03)
            SVC->>DB: SELECT reservations WHERE status='booked' AND end_time < now
            SVC->>DB: UPDATE reservations SET refund_amount=0, status='closed'
        end

        SVC->>DB: reconcile_all_chargers(db, now) & COMMIT
    end
```

---

## 9. SD-08 — Admin chuyển trụ sang `offline` nguyên tử (`UC-09`, `EB-08`)

```mermaid
sequenceDiagram
    autonumber
    actor A as Admin
    participant API as POST /api/admin/chargers/{id}/status
    participant DEP as deps.get_current_admin
    participant CS as charger_service.set_charger_offline
    participant SET as settle_session
    participant DB as PostgreSQL

    A->>API: { status: "offline" } (+ Bearer Admin token)
    API->>DEP: Kiểm tra user.is_admin == True
    API->>CS: set_charger_offline(db, charger_id)

    Note over CS,DB: Thực thi toàn bộ trong 1 database transaction duy nhất
    CS->>DB: SELECT charger WHERE id = ? FOR UPDATE
    CS->>DB: SELECT session WHERE charger_id = ? AND status='charging' FOR UPDATE

    opt Có phiên đang sạc
        CS->>SET: settle_session(free_of_charge=True)
        alt User App
            Note over SET: Hoàn 100% cọc/không thu phí phiên bị ngắt
        else Khách vãng lai
            Note over SET: total_amount = 0.00, payment.amount = 0.00
        end
    end

    CS->>DB: SELECT reservations WHERE charger_id = ? AND status='booked' FOR UPDATE
    loop Từng reservation bị ảnh hưởng
        CS->>DB: UPDATE users SET balance += deposit_amount
        CS->>DB: UPDATE reservations SET refund_amount=deposit_amount, status='closed'
    end

    CS->>DB: UPDATE chargers SET status='offline'
    CS->>DB: COMMIT
    CS-->>A: 200 { charger, stopped_sessions, refunded_reservations }
```
