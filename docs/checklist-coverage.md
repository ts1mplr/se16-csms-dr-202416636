# Đối chiếu đầu mục bàn giao

Bảng đối chiếu theo tên đầu mục của checklist được cung cấp. Số lượng, tên người, dự án và kết quả điền sẵn trong bản mẫu không phải bằng chứng của CSMS. Tình trạng dưới đây phân biệt tài liệu có trong repo với kết quả thực thi thực tế; slide và video không thuộc phạm vi đối chiếu.

| Đầu mục | Tài liệu hoặc sản phẩm CSMS | Tình trạng và phần còn lại |
|---|---|---|
| Product Vision | [Tầm nhìn](product-vision.md) | Có tài liệu. |
| Product Backlog | [Backlog](product-backlog.md) | Có PBI và tiêu chí nghiệm thu. |
| Sprint Backlogs | [Hai sprint](sprint-backlogs.md) | Có hai backlog. |
| User Stories | [US-01–06](user-stories.md) | Có sáu mục tiêu với điều kiện chấp nhận và mã ca kiểm thử. |
| Prototype / Wireframe | [Wireframe](prototype-wireframe.md), [giao diện](frontend-ui.md) | Có sơ đồ tóm tắt các trang hiện hành; kiểm tra trực tiếp giao diện khi nghiệm thu. |
| UML: Use Case, Activity, Class, Sequence, Component, Deployment | [Danh mục sơ đồ](uml-diagrams.md) | Có đủ sáu loại với nguồn được liên kết. |
| Database ERD | [ERD](database-erd.md), [DDL](../backend/db/init.sql) | Có sơ đồ và lược đồ chi tiết. |
| Test plan | [Kế hoạch](test-plan.md) | Có phạm vi và điều kiện kiểm thử. |
| Functional test case | [TC01–17, TC01-R1–R4 và TC-H01–07](functional-test-cases.md) | Có ca kiểm thử chức năng, ca hồi quy và kết quả mong đợi. Xem báo cáo thực thi. |
| UI test case | [Ca UI](../tests/ui-test-cases.md), [smoke Playwright](../tests/smoke/browser_ui.py) | Smoke tự động bao phủ các luồng chính và ca hồi quy, ghi phạm vi và ảnh trong báo cáo. |
| Integration test case | [IT01–08](integration-test-cases.md) | Có đầu vào, thao tác, kết quả và đường dẫn bộ tự động. |
| Test scenario | [Kịch bản](test-scenario.md) | Có nhóm kịch bản và liên kết ca. |
| Test data | [Dữ liệu](test-data.md), [seed](../backend/app/seed.py) | Có dữ liệu mẫu và fixture. |
| Báo cáo kiểm thử / Test execution report | [Tổng hợp](test-report.md), [thực thi](test-execution-report.md) | Chỉ ghi kết quả có bằng chứng; các nhóm chưa chạy được đánh dấu. |
| Bug report | [Báo cáo lỗi](bug-report.md) | Có ghi nhận và ca liên quan; không khẳng định trạng thái mới nếu chưa kiểm tra lại. |
| Evidence | [Kết quả thực thi](evidence/test-run.md), [ảnh UI](evidence/README.md) | Có kết quả unit, ASGI, gateway và ảnh smoke UI hiện tại. |
| Regression checklist | [Checklist hồi quy](../tests/regression-checklist.md) | Có danh sách và điều kiện đạt; cần ghi kết quả mỗi đợt. |
| Design pattern: Singleton, MVC, Strategy, Observer | [Singleton](design-pattern-singleton.md), [MVC](mvc-architecture.md), [Strategy](design-pattern-strategy.md), [Observer](design-patterns.md#observer-khi-phiên-đã-được-quyết-toán) | Có mô tả liên hệ code; Singleton là vòng đời tài nguyên theo tiến trình. |
| Increment cuối | [Gói bàn giao](release.md) | Có cấu hình và hướng dẫn; xác nhận phát hành cần chạy các kiểm tra còn thiếu. |
| Traceability matrix | [Ma trận](traceability-matrix.md) | Có truy vết BR, BRL, FR, UC, TC và NFR. |
| Deployment Guide | [Triển khai](deployment-guide.md) | Có hướng dẫn. |
| Source code + Build | [Build](build.md), [mã nguồn](../README.md) | Có mã, Dockerfile và Compose. |
| Môi trường Deploy | [Môi trường](deploy-environment.md) | Có cấu hình dev và hướng dẫn môi trường từ xa. |
| DB + account | [DB và tài khoản](db-and-accounts.md) | Có hướng dẫn seed và cấu hình. |
| Link demo + account | [Kịch bản và tài khoản](demo-and-accounts.md) | Có địa chỉ local; chưa có URL từ xa được xác nhận. |
| Hoàn thành theo User Story / PBI; Sprint 1, Sprint 2 | [PBI](pbi-completion.md), [Sprint 1](sprint-1-completion.md), [Sprint 2](sprint-2-completion.md) | Có liên kết sản phẩm theo PBI; triển khai không đồng nghĩa mọi ca đã được chạy lại. |
| Tổng hợp nhiệm vụ kỹ thuật: backend API, UI, DB, tài liệu, kiểm thử | [Tổng hợp](technical-tasks-summary.md) | Có đường dẫn từng nhóm sản phẩm. |
| Commits & PRs; Thành viên & Đóng góp | [Đóng góp](contributions.md) | Có phân công và lệnh thống kê Git; cần đối chiếu lịch sử thực tế trước khi nộp số lượng hoặc gán tác giả. |

Một tài liệu có thể phục vụ nhiều dòng checklist. Các tài liệu kiến trúc, API và quy tắc bổ trợ cho việc hiểu và chạy dự án nên không bị coi là thừa chỉ vì không có dòng riêng.
