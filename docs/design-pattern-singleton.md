# Vòng đời tài nguyên

Engine và session factory dùng chung trong từng tiến trình. Mỗi yêu cầu và mỗi chu kỳ ticker mở AsyncSession riêng. Việc đồng bộ giữa tiến trình dựa trên khóa giao dịch PostgreSQL.

[Xem thêm](design-patterns.md)
