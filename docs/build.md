# Quy trình build

Docker Compose đóng gói frontend, backend và gateway. Frontend chạy `npm test`, kiểm tra kiểu và build Vite trước khi đưa tài nguyên vào Nginx. Backend và gateway ghim phiên bản thư viện trực tiếp đã kiểm tra, frontend dùng package-lock.json. Dùng `docker compose build` để dựng riêng ba image.

GitLab lưu đầu ra unit, ASGI và gateway ở artifact `test-results/` của job `test-dev`, cùng Git SHA đã kiểm tra. Xem [hướng dẫn triển khai](deployment-guide.md) và [cách chạy lại](../tests/README.md).
