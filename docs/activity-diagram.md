# Activity Diagrams — CSMS

Các sơ đồ dưới đây mô tả các nhánh nghiệp vụ chính và trường hợp biên trong `AGENTS.md`. Mỗi sơ đồ dùng swimlane để phân biệt tác nhân với xử lý của hệ thống.

## AD-01 — Đặt trước và hủy lịch (UC-03, UC-04)

```mermaid
flowchart TD
    subgraph USER["Người dùng"]
        A([Bắt đầu]) --> B[Chọn trụ và nhập thời gian]
        B --> C[Gửi yêu cầu đặt trước]
        U[Chọn lịch và gửi yêu cầu hủy]
    end

    subgraph SYSTEM["Hệ thống"]
        D{Hợp lệ: 15 phút–24 giờ và báo trước ít nhất 1 giờ?}
        E{Trụ tồn tại và không offline?}
        F{Có lịch booked bị trùng?}
        G[Tính cọc = thời lượng × đơn giá giờ]
        H{Số dư đủ tiền cọc?}
        I[Trừ cọc và tạo reservation booked]
        J([Đặt lịch thành công])
        K([Từ chối và trả lý do])
        L{Lịch thuộc người dùng và còn booked?}
        M{Đã đến giờ bắt đầu?}
        N{Còn ít nhất 1 giờ?}
        O[Hoàn 100% tiền cọc]
        P[Hoàn 50% tiền cọc]
        Q[Đóng reservation và đồng bộ trạng thái trụ]
        R([Hủy lịch thành công])

        D -->|Có| E
        D -->|Không| K
        E -->|Có| F
        E -->|Không| K
        F -->|Không| G
        F -->|Có| K
        G --> H
        H -->|Có| I
        H -->|Không| K
        I --> J
        L -->|Có| M
        L -->|Không| K
        M -->|Không| N
        M -->|Có| K
        N -->|Có| O
        N -->|Không| P
        O --> Q
        P --> Q
        Q --> R
    end

    C --> D
    U --> L
    J --> S([Kết thúc])
    R --> S
```

## AD-02 — Bắt đầu phiên sạc (UC-05, EB-01, EB-04)

```mermaid
flowchart TD
    A([Bắt đầu]) --> B[Người dùng hoặc khách chọn trụ và yêu cầu bắt đầu]
    B --> C{Trụ tồn tại và không offline?}
    C -->|Không| X([Từ chối])
    C -->|Có| D{Đã có phiên charging?}
    D -->|Có| X
    D -->|Không| E{Có reservation booked đang trong khung giờ?}
    E -->|Có| F{Người yêu cầu là chủ lịch?}
    F -->|Không| X
    F -->|Có| J[Tạo session charging cho chủ lịch]
    E -->|Không| G{Người yêu cầu là khách vãng lai?}
    G -->|Không| I{User có lịch tương lai trên trụ?}
    I -->|Có| J
    I -->|Không| K{Ví đủ ít nhất 1 giờ sạc?}
    K -->|Không| X
    K -->|Có| J
    G -->|Có| H{Còn dưới 15 phút tới lịch booked kế tiếp?}
    H -->|Có| X
    H -->|Không| L[Tạo session charging với user_id NULL]
    J --> M[Đặt trạng thái trụ thành charging]
    L --> M
    M --> N([Bắt đầu sạc thành công])
```

## AD-03 — Kết thúc phiên và đối soát tiền (UC-06, UC-08)

```mermaid
flowchart TD
    A([Bắt đầu]) --> B[Người dùng dừng phiên hoặc ticker chốt phiên]
    B --> C{Phiên đang charging?}
    C -->|Không| X([Từ chối phiên đã kết thúc])
    C -->|Có| D[Chốt end_time và tính phí theo thời lượng thực tế]
    D --> E[Đặt session completed]
    E --> F{Là khách vãng lai?}
    F -->|Có| G[Ghi payment bằng tổng phí thực tế]
    F -->|Không| H{Phiên gắn với reservation của user?}
    H -->|Không| I[Trừ tổng phí từ ví và ghi payment]
    H -->|Có| J{Kết thúc trước end_time của lịch?}
    J -->|Có| K[Trừ tối đa bằng tiền cọc và hoàn phần cọc dư]
    J -->|Không| L[Trừ phần vượt cọc từ ví, refund bằng 0]
    K --> M[Đóng reservation và ghi payment]
    L --> M
    G --> N[Đặt trụ available]
    I --> N
    M --> N
    N --> O([Kết thúc phiên])
```

Khi user đang sạc theo lịch và lịch kế tiếp có người khác đặt, phiên được phép vượt `end_time` của lịch hiện tại. Ticker chốt phiên tại đúng `start_time` của lịch kế tiếp theo AD-04.

## AD-04 — Ticker nhường trụ và xử lý lịch không đến (UC-07, UC-08, EB-02, EB-03, EB-06)

```mermaid
flowchart TD
    A([Bắt đầu một chu kỳ ticker]) --> B[Lấy các phiên charging]
    B --> C{Có phiên đang chạy?}
    C -->|Có| D[Tìm reservation booked kế tiếp của người khác]
    D --> E{Đã đến start_time của lịch kế tiếp?}
    E -->|Có| F[Chốt phiên tại start_time của reservation kế tiếp]
    F --> G[Đối soát tiền và ghi payment]
    G --> H[Đặt trụ available để chủ lịch bắt đầu]
    E -->|Không| I[Tiếp tục phiên, kể cả khi đã qua end_time lịch hiện tại]
    C -->|Không| J[Bỏ qua kiểm tra phiên]
    H --> K[Tìm lịch booked đã quá end_time]
    I --> K
    J --> K
    K --> L{Chủ lịch có phiên sạc giao với khung lịch?}
    L -->|Có| M[Giữ nguyên lịch theo phiên đã tham dự]
    L -->|Không| N[Đóng lịch, refund_amount = 0]
    M --> O[Đồng bộ trạng thái trụ]
    N --> O
    O --> P{Còn phiên hoặc lịch cần xử lý?}
    P -->|Có| C
    P -->|Không| Q([Chờ chu kỳ tiếp theo])
```

## AD-05 — Admin chuyển trụ sang offline (UC-09, EB-08)

```mermaid
flowchart TD
    A([Admin yêu cầu chuyển trụ offline]) --> B[Khóa trụ trong transaction]
    B --> C{Trụ tồn tại?}
    C -->|Không| X([Trả lỗi không tìm thấy trụ])
    C -->|Có| D{Có phiên charging?}
    D -->|Có| E[Ngắt phiên ngay và đặt phí phiên bằng 0]
    E --> F{Phiên thuộc user?}
    F -->|Có| G[Hoàn cọc đang giữ và ghi payment 0]
    F -->|Không| H[Ghi payment 0 cho khách]
    D -->|Không| I[Bỏ qua xử lý phiên]
    G --> J[Lấy các reservation booked trên trụ]
    H --> J
    I --> J
    J --> K{Còn reservation booked?}
    K -->|Có| L[Hoàn 100% cọc cho chủ từng lịch và đóng lịch]
    K -->|Không| M[Bỏ qua xử lý lịch]
    L --> N[Đặt trạng thái trụ offline]
    M --> N
    N --> O[Commit toàn bộ thay đổi]
    O --> P([Không cho đặt hoặc sạc khi trụ offline])
```

## Đối chiếu đặc tả

| Sơ đồ | Luồng | Trường hợp được thể hiện |
| --- | --- | --- |
| AD-01 | Đặt trước và hủy | Lịch trùng, trụ offline, thiếu tiền cọc, hoàn 100% hoặc 50%, từ chối hủy sau giờ bắt đầu |
| AD-02 | Bắt đầu sạc | Trụ offline, phiên đang chạy, chỉ chủ lịch được vào trong khung giờ, chặn khách dưới 15 phút, user cần đủ số dư khi sạc tự do |
| AD-03 | Kết thúc và đối soát | Guest trả sau, hoàn cọc khi kết thúc sớm, trừ phần vượt cọc, trả trụ sau khi chốt |
| AD-04 | Ticker | Ngắt tại giờ lịch kế tiếp, tiếp tục qua `end_time` hiện tại, đóng lịch no-show và giữ cọc |
| AD-05 | Admin offline | Ngắt phiên miễn phí, hoàn cọc lịch booked và cập nhật trạng thái trong một transaction |

Các quy tắc và mã trạng thái trong sơ đồ được đối chiếu với [đặc tả UC/EB](../AGENTS.md) và các service `reservation_service.py`, `session_service.py`, `ticker.py`, `charger_service.py`.
