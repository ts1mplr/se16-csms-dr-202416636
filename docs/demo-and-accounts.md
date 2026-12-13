# Link Demo & Thông tin Tài khoản kiểm thử — CSMS

Tài liệu này cung cấp địa chỉ truy cập bản demo, cách khởi chạy nhanh tại máy cục bộ và danh sách tài khoản/dữ liệu mẫu cho từng vai trò trong hệ thống CSMS (Dòng 39 checklist).

---

## 1. Link Demo & Địa chỉ truy cập

- **Môi trường public (Internet):** Hiện dự án **chưa triển khai lên server public**; toàn bộ quá trình demo và nghiệm thu chạy trực tiếp trên máy cục bộ qua Docker Compose ([`compose.yaml`](../compose.yaml)).

### 1.1 Địa chỉ & cổng khi chạy Docker Compose (khuyên dùng)

| Thành phần | Địa chỉ truy cập | Ghi chú |
| --- | --- | --- |
| **Giao diện web (Frontend)** | `http://localhost:5173` | Nginx phục vụ React SPA và proxy `/api/` sang `backend:8000` |
| **Backend REST API** | `http://localhost:8000` | FastAPI + Uvicorn |
| **Swagger UI (API Docs)** | `http://localhost:8000/docs` | Tài liệu tương tác OpenAPI, hỗ trợ test API trực tiếp |
| **Health Check** | `http://localhost:8000/api/health` | Trả về `{"status": "ok"}` |
| **PostgreSQL** | `db:5432` *(chỉ trong mạng Docker)* | Không mở cổng ra máy host theo `compose.yaml` |

### 1.2 Địa chỉ khi chạy phát triển cục bộ (Dev mode)

- **Frontend (`npm run dev`):** `http://localhost:5173` (file [`frontend/app/vite.config.ts`](../frontend/app/vite.config.ts) proxy `/api` về `http://localhost:8001`).
- **Backend (`fastapi dev app/main.py --port 8001`):** `http://localhost:8001`.

---

## 2. Hướng dẫn khởi chạy bản Demo nhanh

Chi tiết cấu hình và build tooling xem thêm tại [`docs/build.md`](./build.md).

```bash
# 1. Tạo file biến môi trường từ mẫu
cp .env.example .env          # Trên Windows PowerShell: Copy-Item .env.example .env

# 2. Dựng và khởi động 3 container (db, backend, frontend)
docker compose up --build -d

# 3. Kiểm tra hệ thống đã sẵn sàng
curl http://localhost:8000/api/health
```

Để reset toàn bộ dữ liệu demo về trạng thái ban đầu:
```bash
docker compose down -v
docker compose up -d
```

---

## 3. Tài khoản theo từng vai trò (`backend/app/seed.py`)

Khi backend khởi động, hàm `seed_all` trong [`backend/app/seed.py`](../backend/app/seed.py) tự động khởi tạo bảng và dữ liệu nền (chạy idempotent, không nhân đôi khi khởi động lại).

| Vai trò | Tên đăng nhập | Mật khẩu | Số dư ban đầu | Cách sử dụng / Phạm vi truy cập |
| --- | --- | --- | --- | --- |
| **Admin** *(seed tự động)* | `admin` | `123456` | `5.000.000 ₫` | Cấu hình bởi `ADMIN_USERNAME` / `ADMIN_PASSWORD` trong [`.env.example`](../.env.example). Truy cập `/admin` để xem tổng quan, thêm/sửa/xóa trạm & trụ, chuyển trụ sang `offline`/`available`. *(Lưu ý: nếu chạy không có `.env`, fallback trong `config.py` là `admin` / `admin123`.)* |
| **User thường** *(tự đăng ký)* | Tự chọn (`>= 3` ký tự) | Tự chọn (`>= 6` ký tự) | `0 ₫` | `seed.py` không tạo sẵn user thường. Đăng ký tại `http://localhost:5173/register` hoặc `POST /api/auth/register`, sau đó vào `/profile` nạp ví giả lập (tối đa `100.000.000 ₫`/lần) để đặt trước và sạc xe. |
| **Khách vãng lai (Guest)** | Không cần tài khoản | Không cần | Không dùng ví | Mở thẳng `http://localhost:5173/`, chọn trụ `available` và bấm sạc ngay. Hệ thống cấp `guest_token` (HMAC-SHA256) và Frontend tự lưu tạm để gửi qua header `X-Guest-Token` khi dừng phiên và thanh toán sau. |

---

## 4. Dữ liệu trạm sạc & trụ sạc được seed sẵn

Hàm `seed_all` tạo sẵn **14 trạm sạc** tại Hà Nội với tổng cộng **38 trụ** ở trạng thái `available`, đơn giá dao động từ `25.000 ₫/giờ` đến `50.000 ₫/giờ`:

| STT | Tên / Địa chỉ trạm | Đơn giá (VND/giờ) | Mã các trụ sạc |
| :---: | --- | :---: | --- |
| 1 | Trạm sạc Hồ Tây – 12 Thanh Niên, Tây Hồ, Hà Nội | `35.000` | `HT-01`, `HT-02`, `HT-03` |
| 2 | Trạm sạc Keangnam – Phạm Hùng, Nam Từ Liêm, Hà Nội | `40.000` | `KN-01`, `KN-02` |
| 3 | Trạm sạc Times City – 458 Minh Khai, Hai Bà Trưng, Hà Nội | `30.000` | `TC-01`, `TC-02`, `TC-03` |
| 4 | Trạm sạc Royal City – 72A Nguyễn Trãi, Thanh Xuân, Hà Nội | `25.000` | `RC-01`, `RC-02` |
| 5 | Trạm sạc Lotte Center – 54 Liễu Giai, Ba Đình, Hà Nội | `45.000` | `LC-01`, `LC-02`, `LC-03`, `LC-04` |
| 6 | Trạm sạc Vincom Bà Triệu – 191 Bà Triệu, Hai Bà Trưng, Hà Nội | `38.000` | `BT-01`, `BT-02` |
| 7 | Trạm sạc Aeon Mall Long Biên – 27 Cổ Linh, Long Biên, Hà Nội | `32.000` | `LB-01`, `LB-02`, `LB-03` |
| 8 | Trạm sạc Aeon Mall Hà Đông – Dương Nội, Hà Đông, Hà Nội | `30.000` | `HD-01`, `HD-02`, `HD-03` |
| 9 | Trạm sạc Cầu Giấy – 241 Xuân Thủy, Cầu Giấy, Hà Nội | `35.000` | `CG-01`, `CG-02` |
| 10 | Trạm sạc Mỹ Đình – 18 Lê Đức Thọ, Nam Từ Liêm, Hà Nội | `36.000` | `MD-01`, `MD-02`, `MD-03` |
| 11 | Trạm sạc Đống Đa – 2 Chùa Bộc, Đống Đa, Hà Nội | `33.000` | `DD-01`, `DD-02` |
| 12 | Trạm sạc Hoàn Kiếm – 23 Phan Chu Trinh, Hoàn Kiếm, Hà Nội | `50.000` | `HK-01`, `HK-02` |
| 13 | Trạm sạc Linh Đàm – KĐT Linh Đàm, Hoàng Mai, Hà Nội | `28.000` | `LD-01`, `LD-02`, `LD-03` |
| 14 | Trạm sạc Ocean Park – Đa Tốn, Gia Lâm, Hà Nội | `30.000` | `OP-01`, `OP-02`, `OP-03`, `OP-04` |
