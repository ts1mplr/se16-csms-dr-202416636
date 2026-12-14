# Tổng hợp công việc kiểm thử — CSMS

Tài liệu này thống kê mã nguồn kiểm thử tự động, các kịch bản thủ công và kết quả thực thi của CSMS cho mục **Kiểm thử** (dòng 48 của checklist bàn giao). Đơn vị thống kê chính là số tệp mã nguồn kiểm thử tự động, theo cách tính trong checklist mẫu.

---

## 1. Khối lượng kiểm thử

Bản mã nguồn `f13d38a9` có **1 tệp kiểm thử tự động** chứa **7 hàm kiểm thử pytest**. Hai hàm kiểm tra trực tiếp logic xử lý, năm hàm còn lại gửi yêu cầu HTTP tới backend FastAPI kết nối PostgreSQL.

| Hạng mục | Số lượng | Minh chứng |
| --- | ---: | --- |
| Tệp kiểm thử tự động | 1 | [test_csms_e2e.py](../tests/smoke/test_csms_e2e.py) |
| Ca kiểm thử đơn vị | 2 | Tính phí và xác thực token của khách |
| Ca kiểm thử tích hợp API | 5 | Trạm sạc, tài khoản và ví, lịch đặt, phiên sạc, quản trị |
| Kịch bản E2E thủ công | 3 | [Test Scenario](./test-scenario.md), mục 2–4 |
| Lệnh kiểm tra nhanh API | 1 | [Makefile](../Makefile), lệnh `make test-api` gọi `/api/health` và `/api/stations` |

Cả hai nhóm kiểm thử tự động dùng chung một tệp Python. Khi tổng hợp theo tệp, chỉ tính tệp này một lần. Các kịch bản thủ công và lệnh kiểm tra nhanh được liệt kê riêng để tiện tra cứu.

## 2. Đối chiếu mã nguồn với kết quả thực thi

[Báo cáo thực thi](./test-execution-report.md) ghi nhận **7/7 ca pytest đạt** trong 4,93 giây tại commit `1ceb648`. Bảng dưới ghép mã ca trong báo cáo với số câu lệnh `assert` đếm được trong từng hàm của bản `f13d38a9`.

| Mã ca | Nội dung kiểm tra | Số lệnh `assert` | Kết quả tại `1ceb648` |
| --- | --- | ---: | --- |
| TC-UNIT-01 | Tính tiền theo thời lượng, làm tròn và chuẩn hóa thời gian UTC | 7 | Đạt |
| TC-UNIT-02 | Kiểm tra token khách hợp lệ, sai phiên, sai giá trị hoặc thiếu token | 4 | Đạt |
| TC-STA-01 | Kiểm tra trạng thái API, dữ liệu trạm và tìm địa chỉ tiếng Việt không dấu | 6 | Đạt |
| TC-AUTH-01 | Đăng ký, đăng nhập, đổi mật khẩu và nạp tiền vào ví | 11 | Đạt |
| TC-RES-01 | Kiểm tra thời gian đặt, trừ cọc, chặn lịch trùng và hoàn đủ cọc | 11 | Đạt |
| TC-SES-01 | Bắt đầu và kết thúc phiên khách hoặc người dùng, chặn sạc trùng và kiểm tra số dư | 11 | Đạt |
| TC-ADM-01 | Phân quyền, bảo trì trụ, hoàn cọc, mở lại trụ và kiểm tra điều kiện xóa | 17 | Đạt |
| **Tổng** | **7 ca kiểm thử** | **67** | **7/7 đạt** |

> **⚠️ Hiệu chỉnh 14/12/2026:** bảng trên là bản ghi lịch sử tại commit `1ceb648`. File
> `tests/smoke/test_csms_e2e.py` hiện có **8 hàm test** — `test_station_and_chargers` chưa được tính vào
> bảng. Tổng `assert` thực tế theo AST hiện là **69** (với `test_station_and_chargers` có 2 assert).
> Ngoài ra `backend/tests/` có thêm **16 ca** (`test_pricing.py` 4, `test_architecture.py` 7,
> `test_refund_strategy.py` 5) chạy độc lập với PostgreSQL.

Số 67 là số câu lệnh trong phần thân bảy hàm kiểm thử. Ba câu lệnh khác dùng để kiểm tra dữ liệu chuẩn bị trong các fixture. Hàm `test_station_and_chargers` có khai báo `@pytest.fixture` và tạo trạm cùng các trụ dùng chung, nên được tính vào phần chuẩn bị dữ liệu.

## 3. Kịch bản thủ công và phần cần kiểm tra thêm

| Kịch bản | Luồng nghiệp vụ | Điểm cần đối chiếu |
| --- | --- | --- |
| E2E-1 | Đăng ký, nạp tiền, đặt chỗ và hủy lịch | Số dư trước và sau khi trừ hoặc hoàn cọc |
| E2E-2 | Khách sạc trước giờ đặt của người dùng khác | Điều kiện mở phiên sát mốc 15 phút và thời điểm ngắt phiên |
| E2E-3 | Người dùng sạc quá giờ đặt và Admin chuyển trụ sang bảo trì | Phần phí vượt cọc, trạng thái trụ và tiền hoàn cho các lịch bị ảnh hưởng |

Trên phạm vi rộng hơn gồm cả kiểm tra tĩnh, build và nghiệp vụ, nhóm ghi nhận **31/36 hạng mục đạt, 0 thất bại và 5 chưa chạy hoặc bị chặn**. Mục 3.3 của báo cáo thực thi liệt kê bốn mã ca còn chờ, trong đó TC-SES-02 gộp hai tình huống sạc quá giờ đặt và chạm giới hạn hai giờ. Các nội dung còn lại gồm hoàn 50% cọc, ngắt phiên khách theo lịch kế tiếp và thu cọc khi chủ lịch vắng mặt.

Để chạy lại bộ kiểm thử, xem [hướng dẫn trong thư mục tests](../tests/README.md). Khi cập nhật kết quả, ghi mã commit đã chạy cùng log pytest để đối chiếu với phiên bản bàn giao.
