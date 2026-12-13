# UI Test Cases — Hệ thống Quản lý Trạm Sạc Xe Điện (CSMS)

Tài liệu đặc tả các ca kiểm thử giao diện người dùng (UI Test Cases) cho ứng dụng Frontend (React 19 + TypeScript + Vite + Tailwind CSS + Leaflet) của hệ thống CSMS.

---

## 1. Màn hình Bản đồ Trạm sạc (`MapPage` — `/`)

| Mã TC | Tên ca kiểm thử | Thao tác trên giao diện | Kết quả mong đợi (Expected UI) |
| :--- | :--- | :--- | :--- |
| **UI-MAP-01** | Hiển thị bản đồ mặc định | Truy cập trang chủ `/` | Bản đồ Leaflet (OpenStreetMap) tải thành công, hiển thị đầy đủ 14 marker trạm sạc mẫu tại khu vực Hà Nội và thanh điều hướng `Navbar` phía trên. |
| **UI-MAP-02** | Tìm kiếm địa chỉ tiếng Việt có dấu & không dấu | Nhập `"cau giay"` hoặc `"Cầu Giấy"` vào ô tìm kiếm địa chỉ | Danh sách gợi ý/lọc cập nhật tức thời, bản đồ tự động focus (pan/zoom) tới tọa độ trạm Cầu Giấy. |
| **UI-MAP-03** | Xem chi tiết trụ sạc của trạm | Click chọn một marker trạm sạc trên bản đồ | Panel/danh sách `ChargerCard` hiển thị đúng mã trụ (`code`), đơn giá (`price_per_hour` định dạng VND), và badge trạng thái màu phân biệt (`available`, `charging`, `offline`). |
| **UI-MAP-04** | Nút thao tác theo trạng thái trụ | Quan sát các nút trên `ChargerCard` của trụ `offline` và trụ `available` | Trụ `offline` vô hiệu hóa (disable) nút **Đặt chỗ** và **Sạc ngay**; trụ `available` hiển thị đầy đủ nút thao tác. |
| **UI-MAP-05** | Mở hộp thoại Đặt chỗ (`ReservationDialog`) | Đã đăng nhập User, bấm **Đặt chỗ** trên một trụ `available` | Modal `ReservationDialog` mở ra, hiển thị bộ chọn `start_time`, `end_time`, tự động tính và hiển thị số tiền cọc dự kiến (VND) trước khi xác nhận. |
| **UI-MAP-06** | Validation thời gian đặt chỗ trên UI | Chọn khoảng thời gian đặt `< 15 phút` hoặc `start_time` cách hiện tại `< 1 giờ` | Hiển thị thông báo lỗi màu đỏ rõ ràng ngay dưới form và khóa nút xác nhận đặt chỗ. |
| **UI-MAP-07** | Bắt đầu sạc vãng lai (Guest Mode) | Chưa đăng nhập, bấm **Sạc ngay** trên trụ `available` | Phiên sạc bắt đầu thành công, giao diện hiển thị thanh/thẻ trạng thái phiên đang sạc kèm bộ đếm thời gian chạy thực tế và nút **Dừng sạc**. |

---

## 2. Màn hình Đăng ký & Đăng nhập (`RegisterPage` — `/register`, `LoginPage` — `/login`)

| Mã TC | Tên ca kiểm thử | Thao tác trên giao diện | Kết quả mong đợi (Expected UI) |
| :--- | :--- | :--- | :--- |
| **UI-AUTH-01** | Đăng ký tài khoản hợp lệ | Tại `/register`, nhập `username` mới, `password` hợp lệ và bấm **Đăng ký** | Hiển thị thông báo thành công, tự động điều hướng về trang đăng nhập hoặc trang chủ với trạng thái đã đăng nhập. |
| **UI-AUTH-02** | Báo lỗi trùng tên đăng nhập | Nhập `username` đã tồn tại (ví dụ `admin`) và bấm **Đăng ký** | Hiển thị thông báo lỗi từ API ngay trên form, không làm trắng trang hoặc mất dữ liệu vừa nhập. |
| **UI-AUTH-03** | Đăng nhập sai mật khẩu | Tại `/login`, nhập đúng `username` nhưng sai `password` và bấm **Đăng nhập** | Hiển thị thông báo lỗi xác thực rõ ràng, nút submit thoát trạng thái loading để người dùng nhập lại. |
| **UI-AUTH-04** | Cập nhật Navbar sau khi đăng nhập | Đăng nhập thành công với tài khoản User | `Navbar` ẩn nút **Đăng nhập / Đăng ký**, hiển thị tên người dùng, số dư ví VND hiện tại và liên kết tới trang **Tài khoản** (`/profile`). |

---

## 3. Màn hình Tài khoản & Ví cá nhân (`ProfilePage` — `/profile`)

| Mã TC | Tên ca kiểm thử | Thao tác trên giao diện | Kết quả mong đợi (Expected UI) |
| :--- | :--- | :--- | :--- |
| **UI-PROF-01** | Mở modal Nạp tiền (`TopUpDialog`) | Bấm nút **Nạp tiền** tại trang `/profile` | Modal `TopUpDialog` hiển thị các mệnh giá gợi ý và ô nhập số tiền VND tùy chỉnh. |
| **UI-PROF-02** | Cập nhật số dư ví ngay sau khi nạp | Nhập `500000` trong `TopUpDialog` và bấm **Xác nhận** | Modal đóng lại, số dư ví trên trang `/profile` và trên `Navbar` tăng thêm `500.000 ₫` mà không cần tải lại toàn bộ trang. |
| **UI-PROF-03** | Hủy lịch đặt trước & xem thông báo hoàn cọc | Tại danh sách đặt chỗ trạng thái `booked`, bấm **Hủy lịch** | Hiển thị hộp thoại xác nhận mức hoàn cọc (`100%` nếu trước $\ge 1$ giờ, `50%` nếu $< 1$ giờ), sau khi xác nhận lịch chuyển sang `closed` và số dư ví cập nhật tương ứng. |
| **UI-PROF-04** | Hiển thị lịch sử phiên sạc & thanh toán | Chuyển qua các tab/bảng lịch sử tại `/profile` | Hiển thị đầy đủ danh sách phiên sạc (`charging`/`completed`) và giao dịch thanh toán với định dạng tiền tệ VND và múi giờ rõ ràng. |
| **UI-PROF-05** | Đổi mật khẩu tài khoản | Nhập mật khẩu cũ và mật khẩu mới hợp lệ tại khu vực Đổi mật khẩu | Hiển thị thông báo đổi mật khẩu thành công và xóa trống các ô input mật khẩu. |

---

## 4. Màn hình Quản trị Hệ thống (`AdminPage` — `/admin`)

| Mã TC | Tên ca kiểm thử | Thao tác trên giao diện | Kết quả mong đợi (Expected UI) |
| :--- | :--- | :--- | :--- |
| **UI-ADM-01** | Phân quyền truy cập trang `/admin` | Dùng tài khoản User thường (không phải admin) truy cập URL `/admin` | Giao diện chặn truy cập hoặc tự động điều hướng về trang chủ `/`, không để lộ dữ liệu quản trị. |
| **UI-ADM-02** | Hiển thị thẻ thống kê tổng quan | Đăng nhập tài khoản `admin` và mở `/admin` | Hiển thị đầy đủ các thẻ KPI: tổng số trạm, số trụ theo trạng thái (`available`/`charging`/`offline`), phiên đang chạy, tổng doanh thu và tổng tiền hoàn. |
| **UI-ADM-03** | Thêm mới trạm sạc & trụ sạc | Điền địa chỉ, tọa độ `(lat, lon)`, đơn giá/giờ và bấm **Thêm trạm** | Trạm mới xuất hiện ngay trong bảng quản lý và hiển thị marker tương ứng khi quay lại trang bản đồ `/`. |
| **UI-ADM-04** | Chuyển trụ sang bảo trì (`offline`) | Bấm chuyển trạng thái một trụ từ `available`/`charging` sang `offline` | Hiển thị cảnh báo xác nhận dừng phiên & hoàn cọc tự động; sau khi xác nhận, badge trụ đổi sang `offline` và số liệu tiền hoàn cập nhật. |

---

## 5. Kiểm thử Tương thích & Responsive (Cross-viewport)

| Mã TC | Tên ca kiểm thử | Thao tác trên giao diện | Kết quả mong đợi (Expected UI) |
| :--- | :--- | :--- | :--- |
| **UI-RSP-01** | Giao diện Desktop (`1440x900`) | Mở ứng dụng trên màn hình máy tính | Bản đồ và danh sách trạm/trụ hiển thị cân đối, không tràn ngang (`overflow-x`), modal căn giữa màn hình. |
| **UI-RSP-02** | Giao diện Mobile (`390x844`) | Thu nhỏ khung trình duyệt về kích thước điện thoại | Thanh `Navbar` tự co gọn menu, bảng dữ liệu ở `/profile` và `/admin` cho phép cuộn ngang mượt mà, không bị chồng chữ. |