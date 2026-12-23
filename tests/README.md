# Chạy kiểm thử

Từ gốc repo, sau khi docker compose up -d --build và API sẵn sàng, dùng PowerShell 7.

~~~powershell
docker compose exec -T backend python -m unittest discover -s tests
Get-Content -Raw -Encoding UTF8 tests/smoke/test_csms_e2e.py | docker compose exec -T backend python -
Get-Content -Raw -Encoding UTF8 tests/smoke/gateway.py | docker compose exec -T backend python -
~~~

Trên Linux dùng make test. Cần khởi động backend hoặc chạy `docker compose run --rm backend python -m app.init_db` trước ASGI trên database mới để cài extension `btree_gist`. Tệp test_csms_e2e.py tạo schema riêng, kiểm tra lược đồ và hai tài khoản seed, tự đăng ký các tài xế cần thiết, cố định đồng hồ dịch vụ và dọn schema khi kết thúc. gateway.py dùng HTTP qua Nginx và cổng thật của môi trường giả lập, tạo một tài khoản ngẫu nhiên cùng ba lệnh nạp trong database dev. Chỉ chạy trên dev. Mỗi tiến trình phải thoát với mã 0.

[Điều kiện nghiệm thu](../docs/functional-test-cases.md) · [Kiểm tra UI](ui-test-cases.md) · [Checklist hồi quy](regression-checklist.md)

## Trình duyệt

Cài Playwright cho Python và Microsoft Edge. Chạy `python tests/smoke/browser_ui.py` trên stack dev với tài khoản mẫu user và admin, trụ Hồ Tây rảnh và không có phiên đang chạy. Test dùng vị trí Hà Nội giả lập, kiểm tra tuyến, mất mạng mô phỏng, ngữ cảnh đăng nhập, phiên sạc, lịch sử, nạp hủy, đặt/hủy lịch trên viewport 375 px, quyền admin, dữ liệu sai, báo sự cố và mở lại trụ. Test tạo dữ liệu thử trên dev và chụp ảnh nếu cấu hình. Trình duyệt chạy với hồ sơ tạm. Nếu thông tin tài khoản khác mặc định, đặt `DEMO_USERNAME`, `DEMO_PASSWORD`, `ADMIN_USERNAME`, `ADMIN_PASSWORD` cho tiến trình chạy test.

Khi chạy bằng Chromium của Playwright, đặt `CSMS_BROWSER_CHANNEL` thành chuỗi rỗng. Dùng `CSMS_UI_URL` nếu giao diện dev có địa chỉ khác. URL trả về từ gateway và URL thanh toán phải mở được từ trình duyệt. Đặt `CSMS_EVIDENCE_DIR` thành thư mục đầu ra nếu cần chụp ảnh trong lúc smoke test. Xem [nội dung từng ảnh](../docs/evidence/README.md).

## Unit frontend và tuyến đường

`docker compose build frontend` chạy `npm test` và build TypeScript/Vite trong giai đoạn build. Nếu có Node cài sẵn, có thể chạy `npm test` và `npm run build` tại `frontend/app`. Backend unit gồm [test định tuyến](../backend/tests/test_routing.py); frontend unit gồm [test các đoạn đường](../frontend/app/tests/route-steps.test.mjs). Các unit này không thay thế kiểm tra thủ công TC01-R1–R3 trên bản đồ.
