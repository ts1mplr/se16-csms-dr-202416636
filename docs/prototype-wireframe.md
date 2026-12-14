# Prototype & Wireframe — Hệ thống Quản lý Trạm Sạc Xe Điện (CSMS)

Tài liệu này mô tả chi tiết **luồng màn hình (User Flow)**, **cấu trúc điều hướng (Sitemap)** và **giao diện Wireframe/Prototype** cho các Use Case (`UC-01` → `UC-09`) của hệ thống **CSMS**, bám sát 100% mã nguồn giao diện hiện tại trong [frontend/app/src/](../frontend/app/src/App.tsx).

---

## 1. Kiến trúc màn hình & Sitemap (`App.tsx`)

| Route | Component | Quyền truy cập | Mục đích chính | Use Case liên quan |
| --- | --- | --- | --- | --- |
| `/` | [MapPage.tsx](../frontend/app/src/pages/MapPage.tsx) | Công khai (Khách / User / Admin) | Màn hình mặc định: Bản đồ Leaflet, tìm trạm, xem trụ, bắt đầu/kết thúc sạc, đặt trước | UC-02, UC-03, UC-05, UC-06, UC-07, UC-08 |
| `/login` | [LoginPage.tsx](../frontend/app/src/pages/LoginPage.tsx) | Chưa đăng nhập | Đăng nhập tài khoản User / Admin | UC-01 |
| `/register` | [RegisterPage.tsx](../frontend/app/src/pages/RegisterPage.tsx) | Chưa đăng nhập | Đăng ký tài khoản User mới (ví mặc định `0 ₫`) | UC-01 |
| `/profile` | [ProfilePage.tsx](../frontend/app/src/pages/ProfilePage.tsx) | `RequireAuth` | Ví giả lập, nạp tiền, lịch đặt trước (hủy lịch), lịch sử phiên sạc, thanh toán, đổi mật khẩu | UC-01, UC-04, UC-06 |
| `/admin` | [AdminPage.tsx](../frontend/app/src/pages/AdminPage.tsx) | `RequireAdmin` (`is_admin = true`) | Dashboard thống kê, CRUD trạm & trụ, bật/tắt `offline`, theo dõi phiên/đặt chỗ/thanh toán | UC-09 |
| `*` | `<Navigate to="/" />` | Mọi đối tượng | Điều hướng mọi đường dẫn không hợp lệ về trang Bản đồ | — |

---

## 2. Luồng điều hướng & Tác nghiệp (User Flows)

### 2.1. Sơ đồ điều hướng tổng thể

```mermaid
flowchart TD
    Navbar["Thanh điều hướng (Navbar)"]
    Map["/ : Bản đồ trạm sạc (MapPage)"]
    Login["/login : Đăng nhập (LoginPage)"]
    Reg["/register : Đăng ký (RegisterPage)"]
    Profile["/profile : Tài khoản & Ví (ProfilePage)"]
    Admin["/admin : Quản trị (AdminPage)"]
    Denied["Thông báo: Không có quyền truy cập"]

    Navbar -->|Mặc định / Logo / Bản đồ| Map
    Navbar -->|Nút Đăng nhập| Login
    Navbar -->|Nút Đăng ký| Reg
    Navbar -->|Tab Tài khoản| Profile
    Navbar -->|Tab Quản trị| Admin

    Login <-->|Chuyển đổi| Reg
    Login -->|Thành công| Map
    Reg -->|Thành công| Map

    Profile -->|Chưa đăng nhập| Login
    Admin -->|Chưa đăng nhập| Login
    Admin -->|is_admin = false| Denied
```

### 2.2. Luồng Sạc xe & Đặt trước trên Bản đồ (Khách vãng lai & User App)

```mermaid
flowchart TD
    Start["Mở / (MapPage)"] --> Search["Tìm theo địa chỉ hoặc bấm Marker trên bản đồ"]
    Search --> Detail["Xem chi tiết trạm & danh sách ChargerCard"]
    Detail --> Choice{Chọn thao tác}

    Choice -->|Bấm Đặt trước| AuthCheck{Đã đăng nhập?}
    AuthCheck -->|Chưa| GoLogin["Chuyển sang /login"]
    AuthCheck -->|Rồi| ReserveModal["Mở ReservationDialog (chọn giờ, xem cọc)"]
    ReserveModal -->|Xác nhận| Booked["Trừ cọc vào ví, tạo reservation (booked)"]

    Choice -->|Bấm Bắt đầu sạc| StartCheck{Kiểm tra điều kiện trụ & đối tượng}
    StartCheck -->|Trụ offline / có phiên khác / đang giữ chỗ người khác / khách < 15p| FlashErr["Hiện Flash lỗi màu đỏ"]
    StartCheck -->|User thiếu số dư 1h khi không có lịch| FlashErr
    StartCheck -->|Hợp lệ| Charging["Hiện Banner Đang sạc + đếm giờ & tạm tính (lưu guest_token nếu là khách)"]
    Charging --> StopCheck{Kết thúc phiên}
    StopCheck -->|Bấm Kết thúc phiên| Bill["Hiển thị Modal Hóa đơn phiên sạc & cập nhật số dư"]
    StopCheck -->|Hệ thống tự ngắt UC-07 / UC-09 qua polling 5s| Bill
```

### 2.3. Luồng Quản trị & Bảo trì trụ (`AdminPage` — UC-09)

```mermaid
flowchart LR
    Admin["/admin"] --> KPI["Xem 6 thẻ KPI tổng quan"]
    Admin --> Tabs{Chọn Tab}
    Tabs -->|Trạm & Trụ| StationCRUD["Thêm / Sửa / Xóa trạm"]
    StationCRUD -->|Bấm Xem trụ| ChargerList["Quản lý trụ (Thêm / Đổi mã / Xóa)"]
    ChargerList -->|Bấm Bảo trì| Confirm["Xác nhận ngắt phiên & hoàn 100% cọc"]
    Confirm -->|Xác nhận| Offline["Đặt offline (1 transaction) + hiện Flash số phiên ngắt & lịch hoàn"]
    Tabs -->|Phiên sạc| SessionsTab["Theo dõi lịch sử phiên sạc"]
    Tabs -->|Đặt trước| ResTab["Theo dõi lịch sử đặt trước"]
    Tabs -->|Thanh toán| PayTab["Theo dõi giao dịch & doanh thu"]
```

---

## 3. Đặc tả Wireframe chi tiết từng màn hình

### 3.1. Thanh điều hướng dùng chung (`Navbar.tsx`)

```text
+---------------------------------------------------------------------------------------------------+
| [⚡] CSMS   [Bản đồ]  [Tài khoản]*  [Quản trị]**          (Chưa login): [Đăng nhập] [Đăng ký]    |
|                                                           (Đã login):   [1.000.000 ₫] [Nạp tiền]  |
|                                                                         user (admin)** [Đăng xuất]|
+---------------------------------------------------------------------------------------------------+
*  Chỉ hiển thị khi đã đăng nhập.
** Chỉ hiển thị khi user.is_admin = true.
```

---

### 3.2. Màn hình 1: Bản đồ trạm sạc — `/` (`MapPage.tsx`)

Bố cục chia đôi trên màn hình desktop (`lg:flex-row`, chiều cao `calc(100vh - 64px)`), xếp dọc trên mobile.

#### Trạng thái A: Danh sách trạm mặc định (chưa chọn trạm)

```text
+-------------------------------------------------------+-------------------------------------------+
| [Flash Alert: Đỏ (lỗi) / Xanh (thành công), 6s]       | Tìm trạm sạc theo địa chỉ                 |
|                                                       | [ Ví dụ: Hồ Tây, Times City...          ] |
|                 BẢN ĐỒ LEAFLET.JS                     |-------------------------------------------|
|               (OpenStreetMap - Hà Nội)                | (Nếu đang sạc - Banner màu hổ phách)      |
|                                                       | | ⚡ Đang sạc · Trụ HT-01 (khách) 00:12:30| |
|        (⚡) Marker trạm bình thường (#059669)         | | Hồ Tây · tạm tính 7.292 ₫ [Kết thúc]  | |
|        (⚡) Marker trạm đang chọn (#0284c7)           |-------------------------------------------|
|                                                       | 14 trạm sạc · chọn trạm trên bản đồ...    |
|   +------------------------------------+              | +---------------------------------------+ |
|   | Popup Marker:                      |              | | Trạm sạc Hồ Tây – 12 Thanh Niên...    | |
|   | Trạm sạc Hồ Tây – 12 Thanh Niên    |              | | 35.000 ₫ / giờ · 3/3 trụ sẵn sàng     | |
|   | 35.000 ₫ / giờ                     |              | +---------------------------------------+ |
|   | 3 trụ · 3 sẵn sàng                 |              | | Trạm sạc Keangnam – Phạm Hùng...      | |
|   +------------------------------------+              | | 40.000 ₫ / giờ · 2/2 trụ sẵn sàng     | |
|                                                       | +---------------------------------------+ |
|                                                       | (Nếu chưa đăng nhập)                      |
|                                                       | Bạn đang là khách vãng lai — có thể sạc.. |
+-------------------------------------------------------+-------------------------------------------+
```

#### Trạng thái B: Chi tiết trạm & Danh sách trụ (`ChargerCard.tsx`, polling 5 giây)

```text
+-------------------------------------------------------+-------------------------------------------+
|                                                       | ← Danh sách trạm                          |
|                 BẢN ĐỒ LEAFLET.JS                     |                                           |
|        (FlyToStation zoom >= 15 tới trạm chọn)        | Trạm sạc Hồ Tây – 12 Thanh Niên, Tây Hồ   |
|                                                       | 35.000 ₫ / giờ · 3 trụ                    |
|                                                       |                                           |
|                                                       | +---------------------------------------+ |
|                                                       | | Trụ HT-01                 [Sẵn sàng]  | |
|                                                       | | 35.000 ₫ / giờ                        | |
|                                                       | | Lịch đã đặt:                          | |
|                                                       | | • 14:00 – 15:00                       | |
|                                                       | | [Bắt đầu sạc]  [Đặt trước]            | |
|                                                       | +---------------------------------------+ |
|                                                       | | Trụ HT-02                 [Đang sạc]  | |
|                                                       | | 35.000 ₫ / giờ                        | |
|                                                       | | Phiên bắt đầu lúc 10:15 · khách       | |
|                                                       | | [Kết thúc phiên]* (nếu là phiên mình) | |
|                                                       | +---------------------------------------+ |
|                                                       | | Trụ HT-03                  [Bảo trì]  | |
|                                                       | | 35.000 ₫ / giờ                        | |
|                                                       | | [Đặt trước (disabled)]                | |
|                                                       | +---------------------------------------+ |
+-------------------------------------------------------+-------------------------------------------+
```

#### Các Modal trên `MapPage` & `Navbar`:

1. **Modal Đặt trước (`ReservationDialog.tsx`):**
   ```text
   +-----------------------------------------------+
   | Đặt trước trụ HT-01                       [✕] |
   | Trạm sạc Hồ Tây – 12 Thanh Niên, Tây Hồ       |
   |                                               |
   | Bắt đầu:  [ 2026-12-13T11:30          ]       |
   | Kết thúc: [ 2026-12-13T12:30          ]       |
   | +-------------------------------------------+ |
   | | Thời lượng                      1.00 giờ  | |
   | | Tiền cọc dự kiến               35.000 ₫   | |
   | | Cọc trừ ngay khi đặt. Huỷ ≥1h hoàn 100%,  | |
   | | <1h hoàn 50%.                             | |
   | +-------------------------------------------+ |
   | [Thông báo lỗi nếu có]                        |
   |                       [Huỷ] [Xác nhận đặt]    |
   +-----------------------------------------------+
   ```

2. **Modal Nạp tiền ví giả lập (`TopUpDialog.tsx`):**
   ```text
   +-----------------------------------------------+
   | Nạp tiền ví giả lập                       [✕] |
   | [ 50.000 ₫ ]          [ 100.000 ₫ ]           |
   | [ 500.000 ₫ ]         [ 1.000.000 ₫ ]         |
   |                                               |
   | Số tiền (VND): [ 100000               ]       |
   | [Thông báo thành công / lỗi]                  |
   |                       [Đóng] [Nạp tiền]       |
   +-----------------------------------------------+
   ```

3. **Modal Hóa đơn phiên sạc (`MapPage.tsx`):**
   ```text
   +-----------------------------------------------+
   | Hoá đơn phiên sạc                             |
   | Trụ                                    HT-01  |
   | Bắt đầu                         13/12 10:00   |
   | Kết thúc                        13/12 10:30   |
   | --------------------------------------------- |
   | Tổng tiền                           17.500 ₫  |
   | [                 Đóng                      ] |
   +-----------------------------------------------+
   ```

---

### 3.3. Màn hình 2 & 3: Đăng nhập (`/login`) & Đăng ký (`/register`)

```text
+-----------------------------------+       +-----------------------------------+
| Đăng nhập                         |       | Đăng ký                           |
| Dùng tài khoản để đặt trước và    |       | Tạo tài khoản mới với ví giả lập  |
| thanh toán bằng ví giả lập.       |       | (số dư ban đầu 0 ₫).              |
|                                   |       |                                   |
| Tên đăng nhập                     |       | Tên đăng nhập (min 3 ký tự)       |
| [                               ] |       | [                               ] |
| Mật khẩu                          |       | Mật khẩu (min 6 ký tự)            |
| [                               ] |       | [                               ] |
| [Lỗi đăng nhập nếu có]            |       | Xác nhận mật khẩu                 |
| [          Đăng nhập            ] |       | [                               ] |
|                                   |       | [Lỗi validation nếu có]           |
| Chưa có tài khoản? Đăng ký ngay   |       | [          Tạo tài khoản        ] |
|                                   |       | Đã có tài khoản? Đăng nhập        |
+-----------------------------------+       +-----------------------------------+
```

---

### 3.4. Màn hình 4: Tài khoản cá nhân & Ví — `/profile` (`ProfilePage.tsx`)

```text
+---------------------------------------------------------------------------------------------------+
| [Gradient Banner sky-600 -> emerald-600]                                                          |
| Xin chào, user                                                                                    |
| Số dư ví giả lập: 1.000.000 ₫                                                     [ + Nạp tiền ]  |
+---------------------------------------------------------------------------------------------------+
| Lịch đặt trước của tôi                                                                            |
| Trụ / Trạm           | Khung giờ              | Cọc       | Đã hoàn | Trạng thái    | Thao tác    |
| HT-01 / Hồ Tây       | 13/12 14:00 -> 15:00   | 35.000 ₫  | 0 ₫     | [Đang giữ chỗ]| [ Huỷ ]     |
+---------------------------------------------------------------------------------------------------+
| Phiên sạc của tôi                                                                                 |
| Trụ / Trạm           | Bắt đầu                | Kết thúc  | Tổng tiền | Trạng thái                |
| HT-01 / Hồ Tây       | 13/12 09:00            | 13/12 10h | 35.000 ₫  | [Hoàn tất]                |
+---------------------------------------------------------------------------------------------------+
| Lịch sử thanh toán                                                                                |
| Thời điểm            | Trụ / Trạm             | Phiên     | Số tiền                               |
| 13/12 10:00          | HT-01 / Hồ Tây         | #12       | 35.000 ₫                              |
+---------------------------------------------------------------------------------------------------+
| Đổi mật khẩu                                                                                      |
| Mật khẩu hiện tại: [        ]  Mật khẩu mới: [        ]  Xác nhận: [        ]  [Đổi mật khẩu]     |
+---------------------------------------------------------------------------------------------------+
```

---

### 3.5. Màn hình 5: Bảng điều khiển Quản trị — `/admin` (`AdminPage.tsx`)

```text
+---------------------------------------------------------------------------------------------------+
| Bảng điều khiển quản trị                                                                          |
| Quản lý trạm, trụ sạc, theo dõi phiên sạc và thanh toán.                                          |
|                                                                                                   |
| [Trạm sạc: 14] [Tổng trụ: 39] [Sẵn sàng: 37] [Đang sạc: 1] [Bảo trì: 1] [Doanh thu: 145.000 ₫]    |
|                                                                                                   |
| Tabs: [ Trạm & Trụ ]  [ Phiên sạc ]  [ Đặt trước ]  [ Thanh toán ]                                |
+---------------------------------------------------------------------------------------------------+
| (Tab: Trạm & Trụ)                                                                  [ + Thêm trạm ]|
| +-----------------------------------------------------------------------------------------------+ |
| | Trạm sạc Hồ Tây – 12 Thanh Niên, Tây Hồ, Hà Nội        [Ẩn trụ]  [Sửa]  [Xoá]                | |
| | 35.000 ₫ / giờ · 3 trụ · toạ độ (21.04550, 105.82300)                                         | |
| |-----------------------------------------------------------------------------------------------| |
| | Mã trụ | Trạng thái           | Phiên hiện tại    | Lịch kế tiếp         | Thao tác           | |
| | HT-01  | [Sẵn sàng] [Giữ chỗ] | —                 | 13/12 14:00 -> 15:00 | [Bảo trì][Đổi][Xoá]| |
| | HT-02  | [Đang sạc]           | 13/12 10:15·khách | —                    | [Bảo trì][Đổi][Xoá]| |
| | HT-03  | [Bảo trì]            | —                 | —                    | [Mở lại] [Đổi][Xoá]| |
| | Mã trụ mới [ VD: HT-04 ]  [ + Thêm trụ ]                                                      | |
| +-----------------------------------------------------------------------------------------------+ |
+---------------------------------------------------------------------------------------------------+
```

* **Các tab lịch sử khác trong `/admin`:**
  * **Tab `Phiên sạc`:** Bảng toàn bộ phiên (`#`, `Trụ / Trạm`, `Người dùng` — `Khách vãng lai` hoặc `user #id`, `Bắt đầu`, `Kết thúc`, `Tổng tiền`, `Trạng thái`).
  * **Tab `Đặt trước`:** Bảng toàn bộ lượt đặt (`#`, `Trụ / Trạm`, `User`, `Khung giờ`, `Cọc`, `Đã hoàn`, `Trạng thái`).
  * **Tab `Thanh toán`:** Tổng hợp `Tổng doanh thu ghi nhận` & `Tổng tiền đã hoàn` + bảng giao dịch (`#`, `Thời điểm`, `Phiên`, `Người trả`, `Trụ / Trạm`, `Số tiền`).

---

### 3.6. Màn hình 24: Báo cáo & Phân quyền vận hành — `M-40` *(màn thay thế)*

> **Bối cảnh thiết kế:** Theo bộ 24 màn hình v1, mã **`M-40 AUTHORITY`** (màn phân quyền chuyên biệt)
> ban đầu được dành riêng. Quyết định **D13** đã **gộp** màn này vào hai bề mặt hiện hữu:
> **`M-19`** (báo cáo & thống kê trong `/profile` + `/admin`) và **route `/reports`** tổng hợp.
> Vì vậy bộ màn hình vẫn **đủ 24/24** — `M-40` không bị bỏ trống mà được **hiện thực lại dưới dạng
> bề mặt báo cáo + ma trận quyền** thay cho một màn cấu hình quyền riêng.

**Thành phần hiện thực:**

| Thành phần | Vị trí mã nguồn | Chức năng |
| --- | --- | --- |
| Bảng điều khiển KPI | [`AdminPage.tsx`](../frontend/app/src/pages/AdminPage.tsx) | 6 thẻ KPI: trạm, trụ, sẵn sàng, đang sạc, bảo trì, doanh thu |
| Tab `Phiên sạc` / `Đặt trước` / `Thanh toán` | `AdminPage.tsx` | Báo cáo lịch sử toàn hệ thống (đọc từ `/api/admin/*`) |
| Báo cáo cá nhân | [`ProfilePage.tsx`](../frontend/app/src/pages/ProfilePage.tsx) | Lịch sử phiên, lịch sử thanh toán, lịch đặt trước của `user` |
| Ma trận quyền (thay `M-40`) | [`deps.py`](../backend/app/deps.py), [`AdminPage.tsx`](../frontend/app/src/pages/AdminPage.tsx) | 3 vai trò `Guest` / `User` / `Admin`; `RequireAuth`, `RequireAdmin`, `get_current_admin` |

```text
+---------------------------------------------------------------------------------------------------+
| BÁO CÁO & PHÂN QUYỀN VẬN HÀNH (M-40 → gộp vào M-19 + /reports theo D13)                           |
+---------------------------------------------------------------------------------------------------+
| [ Vai trò: Khách vãng lai | User | Admin ]                                                        |
|                                                                                                   |
| +-- Quyền theo vai trò ----------------------------------------------------------------------+   |
| | Chức năng                        | Guest | User | Admin |                                  |   |
| |----------------------------------|:-----:|:----:|:-----:|                                  |   |
| | Xem bản đồ & tìm trạm (UC-02)    |  ✔    |  ✔   |  ✔    |                                  |   |
| | Đăng ký / Đăng nhập (UC-01)      |  ✔    |  ✔   |  ✔    |                                  |   |
| | Nạp tiền ví (UC-01)              |  —    |  ✔   |  ✔    |                                  |   |
| | Đặt trước / Huỷ lịch (UC-03,04)  |  —    |  ✔   |  ✔    |                                  |   |
| | Bắt đầu / Kết thúc sạc (UC-05,06)|  ✔*   |  ✔   |  ✔    |   *guest dùng guest_token          |   |
| | Quản trị trạm / trụ (UC-09)      |  —    |  —   |  ✔    |                                  |   |
| | Xem lịch sử toàn hệ thống        |  —    |  —   |  ✔    |                                  |   |
| +----------------------------------------------------------------------------------------------+   |
|                                                                                                   |
| +-- Báo cáo tổng hợp (/api/admin/overview) --------------------------------------------------- +   |
| | Doanh thu ghi nhận: 145.000 ₫   |  Tổng đã hoàn: 70.000 ₫  |  Phiên hoàn tất: 12              |   |
| +----------------------------------------------------------------------------------------------+   |
+---------------------------------------------------------------------------------------------------+
```

* **Endpoint phục vụ:** `GET /api/admin/overview`, `GET /api/admin/sessions`, `GET /api/admin/reservations`,
  `GET /api/admin/payments`, `GET /api/sessions/me`, `GET /api/reservations/me`, `GET /api/wallet/payments`.
* **Kiểm soát truy cập:** xem [`docs/mvc-architecture.md`](./mvc-architecture.md) và `deps.py`
  (`OptionalUser` → `CurrentUser` → `CurrentAdmin`).

---

## 4. Prototype HTML tĩnh tương tác

Ngoài tài liệu đặc tả trên, dự án cung cấp kèm bản **Prototype HTML tĩnh** tại [docs/wireframes/index.html](./wireframes/index.html) (có thể mở trực tiếp bằng trình duyệt mà không cần Docker/Vite) cho phép chuyển qua lại giữa 5 màn hình (`Bản đồ`, `Đăng nhập`, `Đăng ký`, `Tài khoản`, `Quản trị`) và các màn phái sinh, chuyển vai trò xem (`Khách vãng lai`, `User`, `Admin`), mở các modal (`Đặt trước`, `Nạp tiền`, `Hóa đơn`) và xem luồng tương tác trực quan.

**Đối chiếu 24 màn hình v1 (M-xx) ↔ bề mặt hiện thực:**

| Nhóm mã màn | Bề mặt hiện thực | Trạng thái |
| --- | --- | --- |
| `M-01`..`M-04` | `LoginPage`, `RegisterPage`, `Navbar`, `TopUpDialog` | ✅ |
| `M-10`..`M-22` | `MapPage`, `StationMap`, `ChargerCard`, `ReservationDialog`, `StatusBadge`, `ProfilePage` | ✅ |
| `M-24`, `M-30`..`M-34` | `AdminPage` (KPI, tab Trạm & Trụ, Phiên sạc, Đặt trước, Thanh toán) | ✅ |
| `M-40` AUTHORITY | **Gộp vào `M-19` + `/reports`** theo quyết định D13 — xem [§3.6](#36-màn-hình-24-báo-cáo--phân-quyền-vận-hành--m-40-màn-thay-thế) | ✅ *(thay thế, không bỏ trống)* |
| **Tổng** | | **24/24** |

---

## 5. Bảng ánh xạ Use Case (`AGENTS.md`) ↔ Giao diện

| Use Case | Màn hình & Thành phần UI | Endpoint API được gọi |
| --- | --- | --- |
| **UC-01** Đăng ký, Đăng nhập, Nạp ví | `LoginPage`, `RegisterPage`, `TopUpDialog` (từ `Navbar` / `ProfilePage`), `ChangePasswordForm` | `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`, `POST /api/auth/change-password`, `POST /api/wallet/topup` |
| **UC-02** Bản đồ & Tìm kiếm trạm | `MapPage` + `StationMap` + ô tìm kiếm + `ChargerCard` | `GET /api/stations?q=...`, `GET /api/stations/{id}` |
| **UC-03** Đặt trước & Đặt cọc | `ChargerCard` (nút `Đặt trước`) → `ReservationDialog` | `POST /api/reservations` |
| **UC-04** Hủy đặt trước & Hoàn cọc | `ProfilePage` (`Lịch đặt trước của tôi`, nút `Huỷ` + `window.confirm`) | `GET /api/reservations/me`, `POST /api/reservations/{id}/cancel` |
| **UC-05** Bắt đầu sạc (User & Khách) | `ChargerCard` (nút `Bắt đầu sạc`) → Banner `Đang sạc` | `POST /api/sessions/start` |
| **UC-06** Kết thúc sạc & Hóa đơn | Banner `Đang sạc` / `ChargerCard` (nút `Kết thúc phiên`) → Modal `Hoá đơn phiên sạc` | `POST /api/sessions/{id}/stop`, `GET /api/sessions/{id}` |
| **UC-07 / UC-08** Ngắt tự động / Sạc quá giờ | `MapPage` polling 5s phát hiện `active_session === null` → tự tải hóa đơn & làm mới số dư | `GET /api/stations/{id}`, `GET /api/sessions/{id}`, `GET /api/auth/me` |
| **UC-09** Admin quản lý & `offline` | `AdminPage` (KPIs, Form trạm/trụ, nút `Bảo trì` / `Mở lại` + Flash thống kê ngắt/hoàn) | `GET /api/admin/overview`, `/api/admin/stations*`, `/api/admin/chargers*`, `POST /api/admin/chargers/{id}/status` |
