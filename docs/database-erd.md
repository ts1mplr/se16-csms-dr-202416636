# Quan hệ trong PostgreSQL

~~~mermaid
erDiagram
    stations ||--o{ chargers : contains
    users ||--o{ reservations : books
    chargers ||--o{ reservations : holds
    users ||--o{ sessions : owns
    chargers ||--o{ sessions : serves
    reservations o|--o| sessions : activates
    users ||--o{ wallet_transactions : records
    reservations o|--o{ wallet_transactions : deposit_or_refund
    sessions o|--o{ wallet_transactions : settlement
~~~

[DDL](../backend/db/init.sql) ghi rõ tên cột và chỉ mục. Hai ràng buộc EXCLUDE áp dụng cho khoảng [đầu, cuối) của lịch booked. Hai chỉ mục duy nhất có điều kiện bảo vệ phiên đang sạc. Chỉ cộng các biến động success khi đối chiếu ví. Cọc âm, hoàn dương, charge là phần phải trả thêm sau cọc. Phí toàn phiên nằm ở total_amount, không cộng thêm cọc vào doanh thu.
