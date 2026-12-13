# Kế hoạch kiểm thử CSMS

**Checklist bàn giao · Dòng 16 · Test Plan**

## 1. Mục tiêu và phạm vi

Đợt kiểm thử đánh giá hệ thống quản lý trạm sạc giả lập trước khi bàn giao. Ưu tiên ba rủi ro ảnh hưởng trực tiếp đến người dùng là tính sai tiền, cấp cùng một trụ cho hai người và cho phép thao tác sai quyền. Mỗi giao dịch cần được đối chiếu trên cả ví, lịch đặt, phiên sạc và trạng thái trụ có liên quan.

Phạm vi gồm giao diện React, API FastAPI, PostgreSQL và tác vụ nền định kỳ (ticker). Hệ thống tính phí theo thời gian sử dụng và đơn giá VND/giờ. Thiết bị sạc vật lý, thanh toán ngân hàng và kiểm thử tải quy mô lớn nằm ngoài phạm vi đợt này.

Căn cứ nghiệm thu gồm [đặc tả nghiệp vụ](../AGENTS.md), [tài liệu API](./api-reference.md) và [kịch bản kiểm thử](./test-scenario.md). Khi kết quả thực tế khác đặc tả, người kiểm thử ghi lại cả hai để nhóm xác định nguyên nhân.

## 2. Phạm vi theo chức năng

P1 gồm các luồng cần đạt trước khi bàn giao. P2 gồm các kiểm tra bổ sung về hiển thị và khả năng sử dụng. Cột cuối chỉ ra phần cần kiểm tra trực tiếp, kể cả khi bộ kiểm thử tự động đã chạy thành công.

| Mã | Chức năng | Kết quả cần kiểm chứng | Cách kiểm tra |
| --- | --- | --- | --- |
| UC-01 · P1 | Tài khoản và ví | Từ chối tên đăng nhập trùng, mật khẩu sai và số tiền nạp ≤ 0. Nạp hợp lệ làm tăng đúng số dư. Sau khi đổi mật khẩu, người dùng đăng nhập được bằng mật khẩu mới. | Chạy pytest và đối chiếu ví trên giao diện theo E2E-1. |
| UC-02 · P2 | Bản đồ và tìm kiếm | Tìm cùng địa chỉ có dấu, không dấu và khác kiểu chữ cho ra cùng trạm. Chi tiết trụ khớp với đơn giá, lịch và trạng thái từ API. | Kiểm tra dữ liệu mẫu qua API, sau đó tìm kiếm và chọn trạm trên bản đồ. |
| UC-03 · P1 | Đặt chỗ và đặt cọc | Chấp nhận thời lượng từ 15 phút đến 24 giờ khi đủ tiền và đủ thời gian báo trước. Từ chối lịch trùng hoặc ví thiếu tiền. Một lịch thành công chỉ trừ cọc một lần. | Chạy E2E-1, thử các giá trị biên và hai yêu cầu đồng thời theo EB-07. |
| UC-04 · P1 | Hủy lịch | Hoàn 100% khi còn ít nhất 1 giờ, 50% khi còn dưới 1 giờ và lịch chưa bắt đầu. Hủy lại không làm tăng ví lần nữa. | Dùng hai lịch độc lập, đối chiếu số dư và `refund_amount`. |
| UC-05 · P1 | Bắt đầu sạc | Kiểm tra khách vãng lai, chủ lịch đến muộn và người dùng sạc tự do. Từ chối phiên thứ hai trên trụ đang sạc và người dùng tự do có ví dưới mức phí một giờ. | Chạy pytest, E2E-2 và các ca EB-01, EB-02, EB-04, EB-07. |
| UC-06 · P1 | Dừng sạc và quyết toán | Khách dùng sai token bị từ chối. Dừng hợp lệ chốt phí theo thời lượng thực, hoàn cọc dư khi kết thúc sớm và giải phóng trụ. | So sánh thời điểm bắt đầu, kết thúc, phí và số dư theo EB-05. |
| UC-07 · P1 | Nhường trụ | Phiên trước kết thúc tại giờ bắt đầu lịch của người khác. Chủ lịch kế tiếp có thể bắt đầu sạc. | Chạy E2E-2 và so sánh thời điểm tính phí với giờ đặt. |
| UC-08 · P1 | Sạc quá giờ | Phiên tiếp tục qua cuối lịch khi trụ còn trống. Phần vượt cọc được tính đúng. Kiểm tra riêng giới hạn phiên 2 giờ. | Chạy E2E-3, EB-06 và ca giới hạn thời lượng ở mục 4. |
| UC-09 · P1 | Quản trị | User thường bị từ chối quyền quản trị. Admin thêm, sửa trạm và trụ, chỉ xóa được đối tượng đủ điều kiện. Chuyển offline xử lý đồng thời phiên và các lịch bị ảnh hưởng. | Chạy pytest, E2E-3 và biến thể EB-08. Đối chiếu lịch sử trên trang quản trị. |

## 3. Môi trường và dữ liệu

### Kiểm thử tự động

Dùng Python 3.12, các thư viện trong [requirements.txt](../backend/requirements.txt), pytest, httpx và một cơ sở dữ liệu PostgreSQL riêng cho kiểm thử. Chuẩn bị cơ sở dữ liệu trống với thông tin kết nối phù hợp trước lần chạy đầu. Bộ test tạo tài khoản, trạm, lịch và giao dịch thật trong cơ sở dữ liệu này.

Từ thư mục gốc, chạy các lệnh sau trong Bash hoặc WSL. Ví dụ dùng PostgreSQL cục bộ ở cổng 5433. Thay `DATABASE_URL` theo môi trường thực tế.

```bash
cd backend
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt pytest httpx
.venv/bin/python -m compileall -q app
DATABASE_URL="postgresql+asyncpg://csms:csms@localhost:5433/csms" \
  .venv/bin/python -m pytest ../tests/smoke/test_csms_e2e.py -v
```

[Bộ test](../tests/smoke/test_csms_e2e.py) tự khởi động Uvicorn, mặc định ở cổng 8011, và kiểm tra `/api/health` trước các ca HTTP. Có thể đặt `CSMS_TEST_PORT` nếu cổng đang bận. Ghi lại chu kỳ ticker thực tế. Bộ test mặc định dùng 2 giây khi biến môi trường chưa được đặt.

Với frontend, mở terminal mới tại thư mục gốc và dùng phiên bản Node.js theo [hướng dẫn build](./build.md).

```bash
cd frontend/app
npm ci
npm run lint
npm run build
```

### Kiểm thử thủ công

Khởi động ứng dụng theo [hướng dẫn demo](./demo-and-accounts.md). Với Docker Compose, mở giao diện tại `http://localhost:5173` và kiểm tra `http://localhost:8000/api/health`. PostgreSQL trong Compose dùng địa chỉ nội bộ `db:5432`. Ví dụ pytest ở trên dùng một cơ sở dữ liệu cục bộ riêng.

Chuẩn bị một Admin, hai User A và B, một cửa sổ khách ẩn danh và các trụ trống. Mỗi ca bắt đầu với trụ riêng hoặc dữ liệu đã khôi phục. Ghi mã trụ, số dư ban đầu, đơn giá và múi giờ. Chuyển các mốc về UTC trước khi đối chiếu với API.

## 4. Kiểm tra biên và đối soát giao dịch

Dùng trụ thử nghiệm giá **60.000 VND/giờ**, ví A có **100.000 VND**. Đặt một giờ làm ví còn 40.000 VND. Mỗi dòng dưới đây là một lần thử độc lập. Tính phí bằng số giây thực tế nhân đơn giá rồi chia 3.600, làm tròn hai chữ số thập phân theo [quy tắc tính tiền](../backend/app/services/pricing.py).

| Trường hợp | Thao tác | Kết quả kỳ vọng |
| --- | --- | --- |
| TC-RES-02 · Hủy lịch | Tạo lịch trước 65 phút. Hủy ngay ở lần thử thứ nhất và sau 6 phút ở lần thứ hai. | Ví lần lượt trở về 100.000 và 70.000 VND. |
| TC-TIC-01 · EB-01, EB-02 | B đặt trước từ thời điểm T. Trên hai trụ độc lập, khách thử vào trước T 14 phút và 16 phút. | Trụ thứ nhất từ chối. Trụ thứ hai cho sạc đến T. Nếu sạc đủ 16 phút, phí là 16.000 VND. |
| TC-TIC-02 · EB-03 | A giữ lịch một giờ, không đến sạc và để lịch hết hạn. | Sau lượt ticker xử lý, lịch chuyển sang `closed`, tiền hoàn bằng 0, ví còn 40.000 VND. Trụ trống trở lại nếu không có phiên khác. |
| EB-04, EB-05 · Đến muộn và dừng sớm | A bắt đầu sau giờ đặt 20 phút, dừng sau khi sạc đúng 30 phút. | Phí 30.000 VND, hoàn 30.000 VND, ví còn 70.000 VND và lịch đóng. |
| TC-SES-02a · EB-06 | A sạc từ đầu lịch một giờ. B có lịch kế tiếp sau khi lịch A kết thúc 15 phút. | Phiên A kéo dài 75 phút, phí 75.000 VND, trừ thêm 15.000 VND, ví còn 25.000 VND. |
| TC-SES-02b · Giới hạn phiên | Cho người dùng có đủ tiền sạc tự do trên trụ trống, không có lịch kế tiếp, qua mốc 2 giờ. | Thời điểm kết thúc bằng thời điểm bắt đầu cộng 2 giờ. Tổng phí 120.000 VND. Chuẩn bị riêng ví 150.000 VND cho ca này. |
| EB-07 · Tranh chấp | A và B gửi đồng thời hai yêu cầu đặt cùng khung giờ. Lặp lại với hai yêu cầu mở phiên trên một trụ trống. | Mỗi lần thử chỉ có một yêu cầu thành công. Kiểm tra số bản ghi, số dư bên bị từ chối và số phiên đang chạy. |
| EB-08 · Offline | Admin khóa trụ có phiên đang chạy và lịch tương lai. Thử riêng phiên khách và phiên User có cọc. | Khách được miễn phí, User được hoàn toàn bộ cọc liên quan. Các lịch bị ảnh hưởng đóng và hoàn đủ cọc. Trụ giữ trạng thái `offline` và từ chối đặt mới. |

Khi có thể cố định đồng hồ trong môi trường thử, kiểm tra thêm đúng 15 phút trước lượt kế tiếp và đúng 60 phút trước khi hủy. Kỳ vọng lần lượt là cho phép khách bắt đầu sạc và hoàn đủ cọc. Với thời lượng đặt, thử 14, 15, 1.440 và 1.441 phút. Chỉ hai giá trị giữa nằm trong khoảng hợp lệ.

Khi chạy theo thời gian thực, ghi thời điểm máy chủ tiếp nhận yêu cầu. Phân biệt thời điểm ticker cập nhật trạng thái với thời điểm kết thúc dùng để tính tiền. Nếu chưa tái hiện chính xác một mốc, ghi rõ mốc đã quan sát và giữ ca đúng biên ở trạng thái chưa chạy.

## 5. Trình tự thực hiện và tiêu chí kết thúc

| Giai đoạn | Người phụ trách | Công việc và đầu ra |
| --- | --- | --- |
| Chuẩn bị | Người kiểm thử | Ghi mã commit, môi trường, dữ liệu đầu vào. Bắt đầu khi API trả 200 ở đường dẫn health, tài khoản hoạt động và trụ thử đã sẵn sàng. |
| Kiểm tra tự động | Người kiểm thử | Lưu log compile, lint, build và pytest. Kiểm tra riêng kết quả từng hàm test. |
| Kiểm tra nghiệp vụ | Người kiểm thử | Chạy ba kịch bản E2E và các ca bổ sung ở mục 4. Tạo lịch trước để có thể kiểm tra giao diện trong lúc chờ các mốc thời gian. |
| Xử lý lỗi | Người phụ trách chức năng và người kiểm thử | Ghi bước tái hiện, sửa lỗi, chạy lại ca lỗi và các luồng liên quan trên commit mới. |
| Tổng kết | Người kiểm thử và trưởng nhóm | Đối chiếu kết quả với các tiêu chí bên dưới, ghi các rủi ro còn mở và quyết định bàn giao. |

Tạm dừng nhóm ca bị ảnh hưởng khi mất kết nối cơ sở dữ liệu, sai dữ liệu đầu vào hoặc API ngừng phản hồi. Khôi phục dữ liệu, kiểm tra lại trạng thái hệ thống và chạy lại từ bước đầu của ca bị gián đoạn.

**Tiêu chí đề xuất để bàn giao**

- Backend biên dịch được, frontend build thành công, lint không có lỗi và các cảnh báo đã được xem xét.
- Bộ pytest chạy thành công. Các ca P1, gồm các biến thể thời gian và đồng thời, đều có bằng chứng đạt.
- Mọi ca P2 đều có kết quả hoặc lý do hoãn kèm người phụ trách. Các lỗi làm sai số dư, sai quyền, trùng phiên hoặc mất dữ liệu đã được sửa và kiểm thử lại thành công.
- Nhóm ghi nhận các ca còn vướng và ảnh hưởng của chúng trước khi quyết định bàn giao.

## 6. Ghi nhận và truy vết

Mỗi lần chạy ghi một dòng cho từng ca hoặc biến thể. Dùng **Pass** khi kết quả khớp kỳ vọng, **Fail** khi có sai lệch, **Blocked** khi có trở ngại và **Not run** khi chưa thực hiện. Ghi riêng số hàm pytest, số ca nghiệp vụ và số bước build để tránh đếm trùng.

| Mã ca | Commit và thời gian | Dữ liệu đầu vào | Kỳ vọng | Thực tế | Trạng thái | Minh chứng hoặc mã lỗi |
| --- | --- | --- | --- | --- | --- | --- |
| TC-RES-02 | — | Cọc 60.000 VND, hủy trước 59 phút | Hoàn 30.000 VND | — | Not run | — |

Dòng trên minh họa cách ghi phiếu. Cập nhật kết quả thực tế vào [báo cáo thực thi](./test-execution-report.md). Với mỗi ca Fail, đính kèm bước tái hiện, mức độ ảnh hưởng, phản hồi API hoặc ảnh giao diện, mã bản sửa và kết quả kiểm thử lại. Che token và thông tin đăng nhập trong minh chứng.
