# Activity Diagram — UC-03 Đặt trước và trừ tiền cọc

```mermaid
flowchart TD
    subgraph USER["Người dùng"]
        A([Bắt đầu]) --> B[Chọn trụ và nhập giờ bắt đầu, kết thúc]
        B --> C[Xác nhận đặt trước]
    end

    subgraph SYSTEM["Hệ thống CSMS"]
        D{Khung giờ hợp lệ?}
        E{Trụ tồn tại và không offline?}
        F{Khung giờ đã có người đặt?}
        G[Tính tiền cọc theo thời lượng và đơn giá giờ]
        H{Số dư đủ tiền cọc?}
        I[Trừ cọc và lưu lịch ở trạng thái booked]
        J([Thông báo đặt thành công])
        K([Thông báo lý do từ chối])

        D -->|Có| E
        D -->|Không| K
        E -->|Có| F
        E -->|Không| K
        F -->|Có| K
        F -->|Không| G
        G --> H
        H -->|Có| I
        H -->|Không| K
        I --> J
    end

    C --> D
```