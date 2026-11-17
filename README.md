# Charging Station Management System



### Database
1. Bảng User
Quản lý tài khoản và số dư để mô phỏng thanh toán phí sạc.

user_id (PK)

username: Tên đăng nhập.

hashed_password: Mật khẩu

balance: Số dư tiền trong ví.

is_admin: Định danh quản trị viên (True: Admin, False: User).

2. Bảng ChargingStation
Đại diện cho phần thân trụ vật lý.

station_id (PK)

station_name: Tên trụ hiển thị (VD: "Trạm sạc Vincom - Trụ 01").

location_name: Tên địa chỉ đặt trụ (dạng text hiển thị cho người dùng đọc).

latitude: Vĩ độ (kiểu số thập phân, dùng cho Map).

longitude: Kinh độ (kiểu số thập phân, dùng cho Map).


3. Bảng Connector
Đại diện cho súng sạc cụ thể gắn trên trụ.

connector_id (PK)

station_id (FK): Khóa ngoại tham chiếu đến bảng ChargingStation.

status: Trạng thái của súng (chỉ còn Available, Charging, Maintenance).

price_per_kwh: Đơn giá điện sạc.

4. Bảng Transaction
Lưu vết một phiên cắm sạc thực tế.

transaction_id (PK)

user_id (FK): Người thực hiện sạc.

connector_id (FK): Súng sạc được sử dụng.

start_time: Thời điểm bắt đầu phiên sạc.

end_time: Thời điểm kết thúc phiên sạc.

energy_consumed: Sản lượng điện tiêu thụ (kWh)

total_cost: Tổng tiền