# Mạng và cấu hình

Trình duyệt gọi localhost:5173/api qua Nginx. Backend kết nối db:5432. Khi nạp, trình duyệt mở localhost:8090. Gateway gửi kết quả tới http://backend:8000/api/wallet/webhook rồi hiển thị liên kết về /profile. Hai tiến trình phải cùng GATEWAY_SECRET.

[Xem thêm](deployment-guide.md)
