# Class Diagram — CSMS (Hệ thống Quản lý Trạm Sạc Xe Điện)

Sơ đồ đầu mô tả thiết kế nghiệp vụ mong muốn. Sơ đồ thứ hai dùng tên lớp và hàm trong backend hiện tại. Xem thêm [Component Diagram](./component-diagram.md) để đặt các lớp trong kiến trúc tổng thể.

## 1. Mô hình nghiệp vụ mục tiêu

```mermaid
classDiagram
    direction TB
    class User {
        +int id
        +str username
        +str password_hash
        +Role role
        +Decimal balance
    }
    class Role {
        <<enumeration>>
        DRIVER
        ADMIN
    }
    class Transaction {
        +int id
        +int user_id
        +str kind
        +Decimal amount
        +datetime created_at
    }
    class ChargingStation {
        +int id
        +str address
        +Decimal lat
        +Decimal lon
        +Decimal price_per_hour
    }
    class Connector {
        +int id
        +int station_id
        +str code
        +ConnectorStatus status
    }
    class ConnectorStatus {
        <<enumeration>>
        AVAILABLE
        RESERVED
        CHARGING
        OFFLINE
    }
    class Reservation {
        +int id
        +int user_id
        +int charger_id
        +datetime start_time
        +datetime end_time
        +Decimal deposit_amount
        +Decimal refund_amount
        +str status
    }
    class ChargingSession {
        +int id
        +int user_id
        +str guest_token_hash
        +int charger_id
        +datetime start_time
        +datetime end_time
        +Decimal total_amount
        +str status
    }
    class BackgroundTickerService {
        <<Singleton>>
        +ticker_loop()
        +run_cycle()
        +auto_stop_for_next_reservation()
        +auto_stop_expired_sessions()
        +forfeit_no_show()
        +reconcile_all()
    }
    User ..> Role
    User "1" --> "0..*" Transaction : sở hữu
    ChargingStation "1" *-- "0..*" Connector : gồm
    Connector ..> ConnectorStatus
    Connector "1" <-- "0..*" Reservation : giữ chỗ
    Connector "1" <-- "0..*" ChargingSession : sử dụng
    User "1" <-- "0..*" Reservation : người đặt
    User "0..1" <-- "0..*" ChargingSession : chủ phiên
    BackgroundTickerService ..> Reservation : xử lý vắng mặt
    BackgroundTickerService ..> ChargingSession : chốt phiên
    BackgroundTickerService ..> Connector : đồng bộ
```

- **Ví VND.** Trong thiết kế này, mỗi biến động ví tạo một bút toán `Transaction`. Số tiền dương biểu thị nạp tiền hoặc hoàn cọc, số âm biểu thị trừ cọc hoặc thu phí. Cập nhật số dư và ghi bút toán phải diễn ra trong cùng giao dịch sau khi khóa hàng người dùng bằng `SELECT ... FOR UPDATE`.
- **Trạm và trụ.** Các trụ cùng trạm dùng chung `price_per_hour`. Trạng thái `RESERVED` biểu thị trụ đang được giữ cho chủ lịch trong khung giờ hiệu lực. Lịch tương lai chưa làm trụ chuyển sang trạng thái này.
- **Chủ phiên.** Phiên đăng nhập dùng `user_id`, phiên khách dùng `guest_token_hash`. Chỉ một trong hai trường có giá trị. Khách không có ví và không thể đặt trước.

## 2. Model và dịch vụ trong backend hiện tại

Các khối `Module` nhóm các hàm Python theo tệp nguồn. Mũi tên nét đứt biểu thị phụ thuộc. Quan hệ giữa các model dùng bội số theo khóa ngoại, trong đó `0..1` nghĩa là có thể thiếu hoặc có tối đa một bản ghi liên quan.

```mermaid
classDiagram
    direction TB
    class User {
        +int id
        +str username
        +str password_hash
        +bool is_admin
        +Decimal balance
    }
    class Station {
        +int id
        +str address
        +Decimal lat
        +Decimal lon
        +Decimal price_per_hour
    }
    class Charger {
        +int id
        +int station_id
        +str code
        +str status
    }
    class Reservation {
        +int id
        +int user_id
        +int charger_id
        +datetime start_time
        +datetime end_time
        +Decimal deposit_amount
        +Decimal refund_amount
        +str status
    }
    class ChargingSession {
        +int id
        +int user_id
        +int charger_id
        +datetime start_time
        +datetime end_time
        +Decimal total_amount
        +str status
    }
    class Payment {
        +int id
        +int session_id
        +int user_id
        +Decimal amount
        +datetime paid_at
    }
    Station "1" *-- "0..*" Charger
    Charger "1" <-- "0..*" Reservation
    Charger "1" <-- "0..*" ChargingSession
    User "1" <-- "0..*" Reservation
    User "0..1" <-- "0..*" ChargingSession
    User "0..1" <-- "0..*" Payment
    ChargingSession "1" -- "0..1" Payment

    class reservation_service {
        <<Module>>
        +create_reservation()
        +cancel_reservation()
    }
    class session_service {
        <<Module>>
        +start_session()
        +stop_session()
        +settle_session()
    }
    class charger_service {
        <<Module>>
        +set_offline()
        +set_available()
        +reconcile_charger()
    }
    class ticker {
        <<Module>>
        +ticker_loop()
        +run_cycle()
        +auto_stop_for_next_reservation()
        +auto_stop_expired_sessions()
        +forfeit_no_show()
        +reconcile_all()
    }
    ticker ..> session_service : settle_session
    ticker ..> charger_service : reconcile_charger
    ticker ..> Reservation : forfeit_no_show
    reservation_service ..> Reservation
    reservation_service ..> User : trừ hoặc hoàn cọc
    session_service ..> ChargingSession
    session_service ..> Payment
    session_service ..> User : quyết toán
    charger_service ..> Charger
    charger_service ..> session_service : settle_session
```

### Đối chiếu với mã nguồn

| Khái niệm | Cách backend triển khai |
| --- | --- |
| Quyền người dùng | [User](../backend/app/models/user.py) lưu `is_admin`. Giá trị `true` tương ứng với `ADMIN`, `false` tương ứng với `DRIVER`. |
| Trạm và trụ | [Station](../backend/app/models/station.py) và [Charger](../backend/app/models/charger.py) ánh xạ tới `stations` và `chargers`. Trụ lưu `available`, `charging` hoặc `offline`. Dịch vụ kiểm tra lịch `booked` đang hiệu lực để xác định quyền sử dụng trụ. |
| Lịch và phiên | [Reservation](../backend/app/models/reservation.py) chuyển từ `booked` sang `closed`. [ChargingSession](../backend/app/models/session.py) chuyển từ `charging` sang `completed`. Phiên đang chạy có `end_time = NULL`. [Hàm tra cứu](../backend/app/db/queries/reservations.py) `find_for_session` tìm lịch tương ứng theo trụ, người dùng và thời gian. Phiên không lưu khóa ngoại `reservation_id`. |
| Khách vãng lai | Phiên và thanh toán có `user_id = NULL`. [Dịch vụ phiên](../backend/app/services/session_service.py) dùng `make_guest_token` và `verify_guest_token` với ID và thời điểm bắt đầu phiên. Bảng `sessions` chưa có cột `guest_token_hash`. |
| Sổ cái ví | [Payment](../backend/app/models/payment.py) ghi khoản thanh toán của một phiên với `session_id` duy nhất và `paid_at` có thể để trống. Tiền cọc và tiền hoàn nằm trên lịch đặt. Backend chưa có model `Transaction` để lưu toàn bộ biến động ví. |

### Khóa hàng và xử lý đồng thời

[Dịch vụ đặt lịch](../backend/app/services/reservation_service.py), [dịch vụ phiên](../backend/app/services/session_service.py) và [dịch vụ trụ](../backend/app/services/charger_service.py) yêu cầu `for_update=True` khi đọc tài khoản để trừ tiền hoặc hoàn cọc. [Repository cơ sở](../backend/app/repositories/base.py) chuyển tùy chọn này thành `with_for_update` của SQLAlchemy. Khi đặt lịch hoặc bắt đầu phiên, dịch vụ còn khóa hàng trụ để tuần tự hóa các yêu cầu cạnh tranh trên cùng trụ.

### Vòng đời tác vụ nền và phạm vi Singleton

[FastAPI lifespan](../backend/app/main.py) khởi tạo một tác vụ `csms-ticker` cho mỗi lần khởi động ứng dụng. Đây là phạm vi của từng tiến trình chạy ứng dụng. Nếu triển khai nhiều worker, mỗi worker có thể chạy một ticker riêng. Mã hiện tại chưa định nghĩa lớp Singleton dùng chung giữa các worker.

Mỗi chu kỳ trong [ticker.py](../backend/app/services/ticker.py) thực hiện lần lượt các bước sau.

1. Chốt phiên ở mốc bắt đầu của lịch kế tiếp cần nhường trụ.
2. Chốt các phiên còn chạy đã đạt giới hạn hai giờ tại mốc `start_time + 2 giờ`.
3. Đóng lịch đã hết hạn mà chủ lịch không đến, với `refund_amount = 0`.
4. Đồng bộ trạng thái trụ và commit. Nếu xảy ra lỗi, tác vụ rollback cả chu kỳ.

Sau mỗi chu kỳ, ticker đợi theo [cấu hình](../backend/app/config.py) `tick_interval_seconds`, mặc định **5 giây**. Thời điểm phát hiện có thể muộn hơn mốc dùng để tính phí.
