# Phối hợp dịch vụ và vòng đời đối tượng

## 4.4. Biểu đồ trình tự

![Hình 4.4. Sơ đồ tuần tự đặt trụ thành công](figures/177.png)

Hình 4.4. Sơ đồ tuần tự đặt trụ thành công

Hai bước đọc và ghi ở hình 4.4 cùng nằm trong giao dịch dữ liệu. Khi lịch xung đột hoặc ví thiếu tiền, dịch vụ hủy giao dịch và trả lý do để ứng dụng hiển thị.

![Hình 4.5. Sơ đồ tuần tự chốt phiên theo yêu cầu hoặc đến hạn](figures/180.png)

Hình 4.5. Sơ đồ tuần tự chốt phiên theo yêu cầu hoặc đến hạn

Tác nhân dừng có thể là tài xế hoặc bộ định thời nội bộ. Nếu cả hai cùng gửi yêu cầu, lần xử lý sau đọc lại kết quả đã lưu. Khi nhiệm vụ chạy lúc 14:00:03 cho lượt đặt lúc 14:00, dịch vụ dùng mốc 14:00 để tính phí.

## Vòng đời của lịch và phiên

![Hình 4.6. Các trạng thái của một lịch đặt](figures/184.png)

Hình 4.6. Các trạng thái của một lịch đặt

Lịch đã sử dụng có thể còn liên kết với phiên sau giờ hẹn. Khi kiểm tra trùng lịch, hệ thống xét khoảng đặt ban đầu. Quyền tiếp tục sạc sau giờ hẹn phụ thuộc vào lượt kế tiếp trên trụ.

![Hình 4.7. Hai kết quả kết thúc của một phiên sạc](figures/187.png)

Hình 4.7. Hai kết quả kết thúc của một phiên sạc

## Khôi phục khi trụ hỏng

Nếu Lan đã dùng 30 phút thưởng trong 50 phút sạc trước khi trụ lỗi, biên nhận ghi 50 phút sử dụng, phí bằng 0 và số phút thưởng tiêu hao cuối cùng bằng 0. Cọc được hoàn đủ. Hệ thống giữ nguyên tiến độ tích lũy trước phiên.

Dịch vụ khóa trụ trước khi duyệt danh sách lịch. Mã lịch là căn cứ kiểm tra khoản hoàn để tránh hoàn hai lần cho cùng một lịch vừa gắn với phiên bị ngắt vừa nằm trong danh sách bị ảnh hưởng.

## Nạp ví qua cổng thanh toán

~~~mermaid
sequenceDiagram
    actor Driver as Tài xế
    participant Web as Trình duyệt
    participant API as Backend
    participant DB as PostgreSQL
    participant GW as Gateway mô phỏng
    Driver->>Web: Nhập số tiền
    Web->>API: POST /api/wallet/topup
    API->>DB: Ghi lệnh pending
    API-->>Web: Trả reference và URL đã ký
    Web->>GW: Mở URL thanh toán
    Driver->>GW: Xác nhận kết quả mô phỏng
    GW->>API: POST /api/wallet/webhook
    API->>DB: Xác minh lệnh và ghi kết quả trong giao dịch
    API-->>GW: Trạng thái đã lưu
    GW-->>Web: Trang kết quả và liên kết về Hồ sơ
    Web->>API: GET /api/wallet/payments và /api/auth/me
    API-->>Web: Lịch sử lệnh và số dư hiện hành
~~~

Hình 4.8. Sơ đồ tuần tự nạp ví thành công qua cổng bên ngoài

CSMS lưu mã lệnh, tài khoản và số tiền trước khi gọi cổng. Khi nhận thông báo từ máy chủ cổng (webhook), dịch vụ xác minh chữ ký, đối chiếu mã lệnh, số tiền và kết quả. Việc trình duyệt trở về trang thành công chỉ kích hoạt tra cứu trạng thái.

| Tình huống | Hành vi của CSMS |
|---|---|
| Xác nhận thành công | Khóa lệnh chờ, ghi có và chuyển lệnh sang thành công trong cùng giao dịch. |
| Thông báo trùng | Đọc trạng thái cuối và phản hồi kết quả đã ghi. Số dư giữ nguyên. |
| Chưa nhận kết quả | Lệnh giữ `pending`; trang Hồ sơ đọc trạng thái đã lưu trong CSMS. |
| Sai số tiền hoặc chữ ký | Không cập nhật ví. Ghi nhận sai lệch để kiểm tra. |
| Cổng xác nhận thất bại hoặc bị hủy | Đóng lệnh với trạng thái `failed` hoặc `cancelled`. Lần thử mới có mã riêng. |

Ví dụ, ví ban đầu có 20.000 đồng. Hai thông báo thành công của cùng lệnh nạp 80.000 đồng phải cho số dư cuối 100.000 đồng. Việc khóa lệnh và ràng buộc duy nhất trên mã tham chiếu cùng bảo vệ điều kiện này.

## Tra cứu tuyến đường

```mermaid
sequenceDiagram
    actor Driver as Tài xế
    participant Web as React và Leaflet
    participant API as API trạm
    participant DB as PostgreSQL
    participant Routing as Dịch vụ định tuyến A*
    participant OSM as Dữ liệu đóng gói hoặc Overpass
    Driver->>Web: Chọn trạm và điểm xuất phát
    Web->>API: GET /api/stations/{id}/route?lat=...&lon=...
    API->>DB: Đọc tọa độ trạm
    API->>Routing: Tính tuyến từ điểm xuất phát đến trạm
    Routing->>OSM: Đọc đồ thị đường
    Routing-->>API: Tuyến, khoảng cách và danh sách đường
    API-->>Web: Kết quả hoặc lỗi
    Web-->>Driver: Vẽ tuyến và các đoạn tiếp cận
```

Dữ liệu Hà Nội được đóng gói; ngoài vùng này dịch vụ dùng Overpass trong giới hạn ở [API](api-reference.md#tuyến-đường-đến-trạm). Các đoạn nối đến mạng đường là khoảng cách thẳng.
