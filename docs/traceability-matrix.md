# Truy vết mục tiêu tới ca kiểm thử

## 6.1. Các kịch bản thử nghiệm

| Mục tiêu | Quy tắc | Chức năng | Ca sử dụng | Ca kiểm thử |
|---|---|---|---|---|
| BR01 | BRL03 | FR01 | UC01 | TC01, [unit A*](../backend/tests/test_routing.py) |
| BR02 | BRL01–07 | FR02–05 | UC02–05 | TC02–10, TC17 |
| BR03 | BRL05–08, 10 | FR03–07 | UC02–07 | TC06–14 |
| BR04 | BRL08–09 | FR05, FR07 | UC05, UC07 | TC11–13 |
| BR05 | BRL11 | FR05, FR08 | UC08–09 | TC15–16 |

## Ma trận nghiệm thu

| Yêu cầu | Điều kiện đạt | Bằng chứng |
|---|---|---|
| NFR01 | Khi hai yêu cầu xung đột chạy đồng thời, chỉ có một lịch hoặc một phiên hợp lệ. | TC03–05 |
| NFR02 | Tài khoản không thể sửa hoặc chốt tài nguyên của người khác. | TC02, TC17 |
| NFR03 | Ticker chạy muộn vẫn tính đến mốc bàn giao, với thời gian xử lý được ghi riêng. | TC08–10 |
| NFR04 | Lệnh nạp, dừng hoặc báo lỗi nhận lại kết quả cũ khi gửi lặp. | TC13–16 |
| NFR05 | Đối chiếu phí và thưởng với biên nhận, cọc và sổ giao dịch. | TC11–16 và [kiểm tra số dư](../tests/regression-checklist.md) |
| PBI-09 | Mỗi phiên đã quyết toán phát một thông báo trong tiến trình sau commit. | [Unit Observer](../backend/tests/test_session_observers.py), [ASGI](../tests/smoke/test_csms_e2e.py) |

Nguồn tình huống và kết quả mong đợi ở [TC01–17](functional-test-cases.md).

## Truy vết từ User Story tới hiện thực

| User Story | Thiết kế | Hiện thực | Bảng và ràng buộc | Hồi quy bổ sung |
|---|---|---|---|---|
| US-01 / UC01 | [SSD](sequence-diagram.md), [UI](frontend-ui.md) | [stations](../backend/app/routers/stations.py), [ChargerCard](../frontend/app/src/components/ChargerCard.tsx) | stations, chargers, reservations | TC-H03, TC-H07 |
| US-02 / UC02–03 | [BPMN](activity-diagram.md), [Strategy](design-pattern-strategy.md) | [reservation_service](../backend/app/services/reservation_service.py), [refund](../backend/app/services/refund.py) | reservations EXCLUDE, wallet_transactions | TC-H02, TC-H07 |
| US-03 / UC04–05 | [SSD sạc](sequence-diagram.md), [Observer](design-patterns.md) | [session_service](../backend/app/services/session_service.py), [sessions](../backend/app/routers/sessions.py) | sessions unique active, users, wallet_transactions | TC-H01, TC-H03, TC-H06 |
| US-04 / UC06 | [SSD nạp ví](sequence-diagram.md) | [wallet](../backend/app/routers/wallet.py), [gateway](../gateway/main.py) | wallet_transactions external_ref unique | TC-H04 |
| US-05 / UC07 | [Mô hình miền](class-diagram.md) | [ProfilePage](../frontend/app/src/pages/ProfilePage.tsx), [SessionReceipt](../frontend/app/src/components/SessionReceipt.tsx) | sessions, reservations, wallet_transactions | TC-H01, TC-H05 |
| US-06 / UC08–09 | [Sơ đồ triển khai và hoạt động](uml-diagrams.md) | [admin router](../backend/app/routers/admin.py), [charger_service](../backend/app/services/charger_service.py) | chargers (station_id, code) unique, reservations, sessions | TC-H06, TC-H07 |

Xem [điều kiện chấp nhận theo US](user-stories.md) và [đặc tả TC-H01–07](functional-test-cases.md#kiểm-thử-hồi-quy).
