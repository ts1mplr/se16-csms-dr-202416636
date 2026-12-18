> Hồ sơ lịch sử của bản trước khi thiết kế lại. Xem [đặc tả hiện hành](README.md) và [kết quả kiểm thử mới](test-report.md).

# Báo cáo Mức độ Hoàn thành Sprint 2 (theo User Story / PBI) — CSMS

Tài liệu tổng hợp tiến độ và trạng thái hoàn thành các hạng mục công việc (Product Backlog Items / User Stories) thuộc **Sprint 2** của dự án **Hệ thống Quản lý Trạm Sạc Xe Điện (CSMS)**.

---

## 1. Mục tiêu Sprint 2
Hoàn thiện toàn bộ luồng nghiệp vụ thời gian thực (đặt lịch trước, sạc trực tiếp, chế độ khách vãng lai), tác vụ nền tự động đồng bộ trạng thái trụ sạc, giao diện quản trị hệ thống và kiểm thử tích hợp/hồi quy toàn trình.

---

## 2. Bảng theo dõi Hoàn thành theo User Story / PBI (Sprint 2)

| Mã PBI / US | Nội dung User Story / Tính năng | Thành phần triển khai (BE / FE / Test) | Trạng thái | Tỷ lệ |
| :--- | :--- | :--- | :--- | :---: |
| **US-06** | Đặt trước khung giờ sạc (`15 phút – 24 giờ`), kiểm tra trùng lịch và khấu trừ cọc tự động | `POST /api/reservations`, `SELECT ... FOR UPDATE`, `ReservationDialog.tsx` | Hoàn thành | 100% |
| **US-07** | Hủy lịch đặt trước và áp dụng chính sách hoàn cọc (`100%` trước $\ge 1$h, `50%` trước $< 1$h) | `POST /api/reservations/{id}/cancel`, `ProfilePage.tsx` | Hoàn thành | 100% |
| **US-08** | Bắt đầu & kết thúc phiên sạc thời gian thực cho người dùng đăng nhập và tính phí theo thời lượng thực tế | `POST /api/sessions/start`, `POST /api/sessions/{id}/stop`, `billing.py` | Hoàn thành | 100% |
| **US-09** | Sạc nhanh không cần đăng nhập (Guest Mode) với mã phiên định danh an toàn | `X-Guest-Token` (`HMAC-SHA256`), chặn trước lịch đặt `< 15` phút, `MapPage.tsx` | Hoàn thành | 100% |
| **US-10** | Tác vụ nền tự động ngắt phiên quá giờ (`2h`), chạm lịch kế tiếp và thu cọc *no-show* | `services/ticker.py` (chu kỳ `5` giây) | Hoàn thành | 100% |
| **US-11** | Quản trị trạm/trụ sạc, thống kê doanh thu — hoàn tiền và chuyển trụ sang bảo trì (`offline`) an toàn | `routers/admin.py` (Atomic Transaction), `AdminPage.tsx` | Hoàn thành | 100% |
| **US-12** | Kiểm thử tự động (Smoke/E2E), kịch bản UI và danh mục kiểm tra hồi quy | `tests/smoke/`, `tests/ui-test-cases.md`, `tests/regression-checklist.md` | Hoàn thành | 100% |

---

## 3. Các hạng mục mở rộng chuyển sang Giai đoạn sau (Out-of-Scope v1 / Backlog tương lai)
* **Tích hợp giao thức phần cứng OCPP thực tế & đo kWh:** Giữ ở mức mô phỏng thời gian thực theo đơn giá giờ (`price_per_hour`) để đảm bảo tính độc lập phần cứng trong phạm vi đồ án.
* **Cổng thanh toán ngân hàng / QR trực tuyến thật:** Sử dụng ví nội bộ giả lập đơn vị VND có khóa đồng thời giao dịch.

---

## 4. Tổng kết Sprint 2
* **Số lượng User Story / PBI cam kết trong Sprint 2:** `7/7`
* **Tỷ lệ hoàn thành Sprint 2:** **100%** (đã tích hợp đầy đủ Backend, Frontend, tài liệu kiến trúc/truy vết và kiểm thử lên nhánh `main`).