# Mức độ hoàn thành theo User Story và PBI

Trạng thái **Đã triển khai** có bằng chứng mã nguồn hoặc tài liệu. Kết quả chạy được ghi tại [báo cáo thực thi](test-execution-report.md).

| Sprint | PBI | User Story | Trạng thái | Bằng chứng |
|---|---|---|---|---|
| 1 | PBI-01 | Nền tảng | Đã triển khai | [DDL](../backend/db/init.sql), [migration](../backend/alembic/versions/0001_initial_schema.py), [seed](../backend/app/seed.py). |
| 1 | PBI-02 | Điều kiện chung | Đã triển khai | [Auth](../backend/app/routers/auth.py), [phân quyền](../backend/app/deps.py), TC02/17. |
| 1 | PBI-03 | US-01 | Đã triển khai | [API trạm](../backend/app/routers/stations.py), [bản đồ](../frontend/app/src/pages/MapPage.tsx), TC01. |
| 1 | PBI-04 | US-02 | Đã triển khai | [Dịch vụ lịch](../backend/app/services/reservation_service.py), [hộp đặt lịch](../frontend/app/src/components/ReservationDialog.tsx), TC03–04/06–07. |
| 2 | PBI-05 | US-03 | Đã triển khai | [Dịch vụ phiên](../backend/app/services/session_service.py), [ticker](../backend/app/services/ticker.py), TC02/05/08–11/17. |
| 2 | PBI-06 | US-03, US-05 | Đã triển khai | [Quyết toán](../backend/app/services/session_service.py), [hồ sơ](../frontend/app/src/pages/ProfilePage.tsx), TC11–13. |
| 2 | PBI-07 | US-04 | Đã triển khai | [API ví](../backend/app/routers/wallet.py), [gateway](../gateway/main.py), TC14 và [smoke nạp ví](../tests/smoke/gateway.py). |
| 2 | PBI-08 | US-06 | Đã triển khai | [API quản trị](../backend/app/routers/admin.py), [dịch vụ trụ](../backend/app/services/charger_service.py), TC15–16. |
| 2 | PBI-09 | US-03, US-06 | Đã triển khai | [Observer](../backend/app/services/session_events.py), [unit](../backend/tests/test_session_observers.py), [smoke ASGI](../tests/smoke/test_csms_e2e.py). |
| 2 | PBI-10 | Bàn giao | Đã triển khai | [Release](release.md), [regression checklist](../tests/regression-checklist.md), [GitLab CI](../.gitlab-ci.yml). |

Xem [Sprint 1](sprint-1-completion.md) và [Sprint 2](sprint-2-completion.md).
