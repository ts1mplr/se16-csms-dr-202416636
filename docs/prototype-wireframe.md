# Wireframe giao diện CSMS

Các sơ đồ bố cục sau tóm tắt giao diện React hiện tại và các trạng thái chính. Cấu trúc chi tiết và nhãn điều khiển được xác định bởi [mã giao diện](../frontend/app/src/App.tsx); dữ liệu được lấy từ API.

## Bản đồ và đặt trụ · `/`

```text
+---------------- Thanh điều hướng ----------------+
| Tìm trạm / tìm gần tôi                           |
| Danh sách trạm        | Bản đồ, trạm và tuyến    |
| Trạm được chọn: giá, trụ, lịch                   |
| Chọn điểm xuất phát / vị trí của tôi / xóa tuyến |
| Khoảng cách và danh sách đường                   |
| Trụ: bắt đầu sạc / đặt lịch                      |
+--------------------------------------------------+
```

Hộp đặt lịch thu giờ bắt đầu, giờ kết thúc và hiển thị cọc. Phiên đang chạy hiển thị trạng thái và thao tác kết thúc; sau khi dừng có biên nhận.

## Đăng nhập và đăng ký · `/login`, `/register`

```text
+---------------- Thanh điều hướng ----------------+
|             Tên tài khoản · Mật khẩu             |
|             Đăng nhập / Đăng ký                  |
|             Liên kết sang biểu mẫu còn lại        |
+--------------------------------------------------+
```

## Hồ sơ · `/profile`

```text
+---------------- Thanh điều hướng ----------------+
| Tài khoản · số dư · thời gian thưởng             |
| Nạp tiền                                         |
| Lịch đặt · phiên sạc · giao dịch ví              |
+--------------------------------------------------+
```

Hộp nạp chuyển người dùng sang gateway mô phỏng. Hồ sơ yêu cầu đăng nhập.

## Quản trị · `/admin`

```text
+---------------- Thanh điều hướng ----------------+
| Tổng quan                                        |
| Trạm và trụ · thêm trạm / trụ · đổi trạng thái  |
| Danh sách phiên · lịch đặt · giao dịch           |
+--------------------------------------------------+
```

Trang yêu cầu tài khoản quản trị. Luồng và kết quả được đối chiếu tại [ca UI](../tests/ui-test-cases.md).
