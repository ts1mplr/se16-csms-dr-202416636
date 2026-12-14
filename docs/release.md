# Increment cuối — CSMS

- Bản ứng viên bàn giao: `main` tại commit `19d64bc`.
- **Trạng thái triển khai: ĐÃ CÔNG KHAI** tại <https://csms.anhduclee.io.vn> (HTTPS).
- Thời điểm kiểm tra cục bộ: 10:13 ngày 14/12/2026 (UTC+07:00).
- Phạm vi: kiểm tra giao diện trả trang và chạy luồng nghiệp vụ qua API của ứng dụng đang hoạt động trên máy cục bộ, đồng thời kiểm chứng bản public.

## Khởi động và truy cập

### Bản public (dùng trực tiếp, không cần cài đặt)

- **Giao diện:** <https://csms.anhduclee.io.vn>
- **API / Swagger:** <https://csms.anhduclee.io.vn/docs>
- **Health check:** <https://csms.anhduclee.io.vn/api/health>

```bash
curl -fsS https://csms.anhduclee.io.vn/api/health    # {"status":"ok"}
```

### Chạy cục bộ

Từ thư mục gốc của repo, dùng Docker Desktop và PowerShell. Xem thêm [README](../README.md) và [hướng dẫn demo và tài khoản](demo-and-accounts.md).

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
docker compose up --build -d
docker compose ps
Invoke-RestMethod http://localhost:8000/api/health
```

- Giao diện: http://localhost:5173
- Swagger: http://localhost:8000/docs
- Health check: http://localhost:8000/api/health

## Kết quả kiểm tra

| Hạng mục | Kết quả thực tế | Trạng thái |
| --- | --- | --- |
| Cấu hình Docker Compose | `docker compose config --quiet` hoàn tất thành công. | Pass |
| Giao diện và backend (local) | Cổng `5173` trả HTTP 200. `GET /api/health` trả `{"status":"ok"}`. | Pass |
| **Triển khai public** | <https://csms.anhduclee.io.vn> trả `200 OK`; `/api/health` trả `{"status":"ok"}`; `/api/stations` trả 14 trạm / 38 trụ. | **Pass** |
| Tìm trạm và xem chi tiết qua API | Tìm `ho tay` trả Trạm sạc Hồ Tây ở 12 Thanh Niên, Tây Hồ, Hà Nội. Trụ `HT-01` sẵn sàng, đơn giá 35.000 VND/giờ. | Pass |
| Tài khoản và ví | Đăng ký, đăng nhập bằng tài khoản kiểm thử mới và nạp thành công 100.000 VND. | Pass |
| Đặt lịch và trừ tiền cọc | Đặt trụ `HT-01` trong 1 giờ. Lịch số 6 chuyển `booked`, cọc 35.000 VND và ví còn 65.000 VND. | Pass |
| Hủy lịch và hoàn tiền cọc | Hủy lịch số 6 trước giờ bắt đầu hơn 1 giờ. Lịch chuyển `closed`, hoàn 35.000 VND và ví trở về 100.000 VND. | Pass |

## Phần còn mở

- Chưa xác nhận image đang chạy **trên server public** được build từ commit `19d64bc` hoặc kiểm tra khởi động mới từ đầu. Quyền truy cập Docker Engine trong phiên kiểm tra chỉ cho phép xác minh cấu hình Compose và quan sát ứng dụng qua HTTP.
- Luồng ticker và các mốc thời gian biên chưa được chạy lại trong lượt kiểm tra này. Xem [báo cáo thực thi kiểm thử của nhóm](test-execution-report.md) để biết phạm vi các lượt đã chạy.
