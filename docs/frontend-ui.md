# Xây dựng giao diện UI — CSMS Frontend

Tài liệu này tổng hợp thiết kế và hiện trạng cài đặt giao diện người dùng (Frontend SPA) của hệ thống CSMS tại [`frontend/app/`](../frontend/app/) (Dòng 45 checklist bàn giao).

---

## 1. Công nghệ & Công cụ Frontend

Thông số từ [`frontend/app/package.json`](../frontend/app/package.json):

| Hạng mục | Thư viện / Phiên bản | Vai trò |
| --- | --- | --- |
| **UI Framework** | `react` `^19.3.1`, `react-dom` `^19.3.1` | Xây dựng giao diện SPA theo component |
| **Ngôn ngữ** | `typescript` `~7.0.2` (`tsc -b`) | Kiểm tra kiểu tĩnh toàn bộ mã nguồn |
| **Build Tool** | `vite` `^8.4.0`, `@vitejs/plugin-react` `^6.3.0` | Dev server (`:5173`, proxy `/api` → `:8001`) và đóng gói production |
| **Routing** | `react-router-dom` `^7.9.0` | Điều hướng 5 route chính và guard phân quyền |
| **Styling** | `tailwindcss` `^4.1.13`, `@tailwindcss/postcss` | Thiết kế responsive utility-first |
| **Bản đồ** | `leaflet` `^1.9.4`, `react-leaflet` `^5.0.0` | Bản đồ OpenStreetMap tương tác cho 14 trạm sạc |
| **Linting** | `oxlint` `^1.94.0` | Kiểm tra chất lượng mã nguồn (`npm run lint`) |

---

## 2. Định tuyến & Phân quyền (`App.tsx`)

Cấu hình trong [`frontend/app/src/App.tsx`](../frontend/app/src/App.tsx) gồm **5 route chính** (cộng route fallback `*` chuyển hướng về `/`):

| Route | Component | Bảo vệ (Route Guard) | Đối tượng truy cập |
| --- | --- | --- | --- |
| `/` | [`MapPage`](../frontend/app/src/pages/MapPage.tsx) | Công khai | Guest, User, Admin *(màn hình mặc định)* |
| `/login` | [`LoginPage`](../frontend/app/src/pages/LoginPage.tsx) | Tự chuyển `/` nếu đã đăng nhập | Guest |
| `/register` | [`RegisterPage`](../frontend/app/src/pages/RegisterPage.tsx) | Tự chuyển `/` nếu đã đăng nhập | Guest |
| `/profile` | [`ProfilePage`](../frontend/app/src/pages/ProfilePage.tsx) | `RequireAuth` *(chuyển `/login` nếu chưa đăng nhập)* | User, Admin |
| `/admin` | [`AdminPage`](../frontend/app/src/pages/AdminPage.tsx) | `RequireAdmin` *(chặn với thông báo nếu `!user.is_admin`)* | Admin |

---

## 3. Danh sách trang (Pages) và thành phần (Components)

### 3.1 5 Trang chính (`frontend/app/src/pages/`)

| File `.tsx` | Chức năng chính | Endpoint kết nối |
| --- | --- | --- |
| [`MapPage.tsx`](../frontend/app/src/pages/MapPage.tsx) | Bản đồ Leaflet, tìm kiếm địa chỉ tiếng Việt, xem danh sách trụ, bắt đầu/dừng phiên sạc (User & Guest), đếm giờ realtime & hiện hóa đơn sau dừng phiên | `GET /stations`, `GET /stations/{id}`, `POST /sessions/start`, `POST /sessions/{id}/stop` |
| [`LoginPage.tsx`](../frontend/app/src/pages/LoginPage.tsx) | Form đăng nhập (`username`, `password`), lưu JWT token qua `AuthContext` | `POST /auth/login` |
| [`RegisterPage.tsx`](../frontend/app/src/pages/RegisterPage.tsx) | Form đăng ký, kiểm tra `username >= 3`, `password >= 6`, khớp mật khẩu xác nhận | `POST /auth/register` |
| [`ProfilePage.tsx`](../frontend/app/src/pages/ProfilePage.tsx) | Hiển thị số dư ví, mở `TopUpDialog`, đổi mật khẩu, theo dõi & hủy lịch đặt trước, lịch sử phiên sạc và thanh toán (polling `5s`) | `GET /reservations/me`, `POST /reservations/{id}/cancel`, `GET /sessions/me`, `GET /wallet/payments`, `POST /auth/change-password` |
| [`AdminPage.tsx`](../frontend/app/src/pages/AdminPage.tsx) | Bảng điều khiển quản trị gồm 4 tab: `Trạm & Trụ` (thêm/sửa/xóa trạm & trụ, đổi trạng thái `available`/`offline`), `Phiên sạc`, `Đặt trước`, `Thanh toán` | `GET /admin/overview`, `/admin/stations*`, `/admin/chargers*`, `GET /admin/{sessions,reservations,payments}` |

### 3.2 6 Component dùng chung (`frontend/app/src/components/`)

| File `.tsx` | Mô tả |
| --- | --- |
| [`Navbar.tsx`](../frontend/app/src/components/Navbar.tsx) | Thanh điều hướng trên cùng: link `Bản đồ`, `Tài khoản`, `Quản trị` (khi là admin), số dư VND, nút `Nạp tiền`, đăng nhập/đăng ký/đăng xuất |
| [`StationMap.tsx`](../frontend/app/src/components/StationMap.tsx) | Bản đồ `MapContainer` (tâm mặc định Hà Nội `[21.0285, 105.8542]`), marker màu xanh lá/xanh dương, popup thông tin trạm và `FlyToStation` khi chọn |
| [`ChargerCard.tsx`](../frontend/app/src/components/ChargerCard.tsx) | Thẻ trụ sạc hiển thị mã trụ, đơn giá, `StatusBadge`, phiên đang chạy, danh sách lịch đặt và nút `Bắt đầu sạc` / `Kết thúc phiên` / `Đặt trước` |
| [`StatusBadge.tsx`](../frontend/app/src/components/StatusBadge.tsx) | Nhãn trạng thái trụ: `Sẵn sàng` (`available`), `Đang giữ chỗ` (`reserved`), `Đang sạc` (`charging`), `Bảo trì` (`offline`) |
| [`ReservationDialog.tsx`](../frontend/app/src/components/ReservationDialog.tsx) | Hộp thoại đặt trước khung giờ (`datetime-local`), tự gợi ý giờ mặc định (`roundUpToNextHalfHour`), tạm tính tiền cọc theo `price_per_hour` và validate trước khi gửi |
| [`TopUpDialog.tsx`](../frontend/app/src/components/TopUpDialog.tsx) | Hộp thoại nạp tiền ví giả lập với 4 mức chọn nhanh (`50.000`, `100.000`, `500.000`, `1.000.000` ₫) và ô nhập số nguyên VND |

---

## 4. Tầng State, API Client & Tiện ích (`context/`, `hooks/`, `api/`, `lib/`)

| Tệp nguồn | Nhiệm vụ |
| --- | --- |
| [`context/AuthContext.tsx`](../frontend/app/src/context/AuthContext.tsx) | Cung cấp `user`, `loading`, `login()`, `register()`, `logout()`, `refresh()`, `topUp()` cho toàn bộ cây component |
| [`hooks/usePolling.ts`](../frontend/app/src/hooks/usePolling.ts) | Gọi callback định kỳ mỗi `5000ms` khi tab đang hiển thị (`document.visibilityState === 'visible'`) để đồng bộ với background `ticker` |
| [`api/client.ts`](../frontend/app/src/api/client.ts) | Wrapper `fetch('/api...')`: tự gắn `Authorization: Bearer` (từ `localStorage` key `csms_token`) và `X-Guest-Token`, chuẩn hóa lỗi FastAPI (`ApiError`) |
| [`api/types.ts`](../frontend/app/src/api/types.ts) | Định nghĩa TypeScript interfaces khớp với Pydantic schemas của Backend |
| [`lib/activeSession.ts`](../frontend/app/src/lib/activeSession.ts) | Lưu/đọc thông tin phiên sạc đang chạy (kể cả `guestToken` của khách vãng lai) trong `localStorage` key `csms_active_session` |
| [`lib/format.ts`](../frontend/app/src/lib/format.ts) | Định dạng tiền `formatVnd()` (`vi-VN`), ngày giờ `formatDateTime()`, thời lượng `HH:MM:SS` (`formatDuration()`), và chuyển đổi `datetime-local` |
