# Báo cáo thực thi kiểm thử

## Kiểm tra mã hiện tại ngày 19/12/2026

Build image backend và frontend bằng Docker; chạy unit backend trong container mới: **24/24 đạt**. Build frontend chạy lại không dùng cache của giai đoạn build: **3/3 unit đạt**, TypeScript và Vite build thành công. Các unit bao gồm định tuyến A* và hiển thị các đoạn đường. Các ca UI tuyến đường, ASGI, gateway và Chromium chưa được chạy lại trong đợt này.
