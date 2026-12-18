# Hợp đồng thao tác

## 3.2. Hợp đồng thao tác

| Thao tác | Điều kiện trước | Trạng thái sau khi thành công |
|---|---|---|
| CO02. Đặt trụ | Tài khoản hợp lệ, lịch không giao nhau, ví đủ cọc. | Lịch và giao dịch cọc cùng tồn tại. Số dư giảm đúng số cọc. |
| CO04. Mở phiên | Tài xế có quyền, trụ hoạt động, có nguồn chi trả. | Một phiên mới có giờ mở và giá cố định. Lịch liên kết nếu có. |
| CO05. Chốt phiên | Phiên đang chạy và đã xác định mốc dừng. | Lưu biên nhận, đồng bộ ví và thưởng, đóng lịch liên quan trong một giao dịch. |
| CO06. Xác nhận nạp | Kết quả hợp lệ, đúng số tiền và mã lệnh đang chờ. | Lệnh chuyển sang thành công. Ví tăng một lần. |

## Tính phí và khả năng tiếp tục sạc

Gọi T là thời lượng sạc, B là thời gian thưởng khả dụng trước phiên, cùng tính bằng phút. Số phút dùng thưởng U = min(T, B). Thời gian thực trả P = T − U. Với đơn giá G đồng/giờ, phí F = P × G / 60. Tính trên thời lượng thực tế và chỉ làm tròn số tiền cuối đến đồng để tránh cộng dồn sai số.

Gọi D là cọc đã thu và W là số dư ví khả dụng sau cọc. Khi phiên bình thường kết thúc, số dư mới bằng W + D − F. D chỉ tham gia phép tính một lần. Giới hạn chi trả tính từ lúc mở là B + 60 × (D + W) / G phút, với G dương. Mỗi thay đổi số dư hoặc lịch kế tiếp đều cần tính lại mốc dừng.

## Cấp thưởng khi quyết toán

Với R là phần tích lũy từ trước, đặt S = R + P. Số phút thưởng mới bằng 60 × ⌊S / 300⌋. Phần tích lũy chuyển tiếp bằng S − 300 × ⌊S / 300⌋. Số phút khả dụng sau phiên bằng B − U cộng thưởng mới. Lưu thời gian theo giây để các phần lẻ của phút vẫn được cộng dồn.

Ví dụ, Lan có 270 phút tích lũy và 30 phút thưởng. Cô cọc 80.000 đồng cho hai giờ ở mức 40.000 đồng/giờ, sau đó sạc 90 phút. Hệ thống tính 60 phút thực trả, thu 40.000 đồng và hoàn 40.000 đồng. Tổng tích lũy 330 phút tạo 60 phút thưởng cho phiên sau và còn dư 30 phút.
