# Gói bàn giao CSMS

Stack gồm React/Nginx, FastAPI, PostgreSQL và gateway mô phỏng. Bản bàn giao bao gồm tra cứu, đặt lịch, sạc, quyết toán, ví, thưởng, xử lý sự cố và theo dõi phiên sau commit.

| Hạng mục | Tài liệu và cấu hình |
|---|---|
| Phạm vi và mức hoàn thành | [Product Backlog](product-backlog.md), [PBI](pbi-completion.md), [Sprint 1](sprint-1-completion.md) và [Sprint 2](sprint-2-completion.md). |
| Nghiệm thu | [Ma trận](traceability-matrix.md), [checklist hồi quy](../tests/regression-checklist.md), [kết quả thực thi](test-execution-report.md). |
| Build và triển khai | [Mã nguồn và build](build.md), [Compose dev](../compose.yaml), [Compose phát hành](../compose.prod.yaml), [pipeline GitLab](../.gitlab-ci.yml) và [hướng dẫn](deployment-guide.md). |
| Dữ liệu và demo | [ERD](database-erd.md), [migration](../backend/alembic/versions/0001_initial_schema.py), [tài khoản và kịch bản](demo-and-accounts.md). |

## Điều kiện phát hành

1. Ghi Git SHA của bản đã kiểm tra và liên kết kết quả CI trong biên bản bàn giao. Pipeline gắn cùng SHA cho image frontend, backend và gateway.
2. Chạy checklist hồi quy trên stack dev trước khi xác nhận gói bàn giao. Khi triển khai, kiểm tra cả API health lẫn tải trang, dữ liệu mẫu và URL trả về của gateway.
3. Chuẩn bị PostgreSQL mới với extension `btree_gist`. Lược đồ hiện hành yêu cầu `sessions.user_id` và dùng `wallet_transactions`; dự án chưa có migration chuyển dữ liệu từ thiết kế cũ. Nạp tiền mở liên kết gateway và chỉ ghi có sau khi có kết quả thành công.
4. Giữ ba image ở cùng revision. Với stack đã có dữ liệu, xác định phương án sao lưu và tương thích lược đồ trước khi thay image.
