# W2 · Chạy lại theo đợt tại trạm 42

Bản thử ngày 18/12/2026, dựa trên main 147059f và phần ngoại lệ db459dd. Dùng dữ liệu mẫu đã có trong repo. Không cần tải lại LaDe. Gói bổ sung chỉ có ba file. Giữ nguyên src/ngoai_le.py, src/interfaces.py và main.py.

## Chạy trong PowerShell tại Smart-Logistics-W2

Sau khi chép ba file vào đúng chỗ, chạy từng dòng. Dùng trực tiếp Python của môi trường W2 để tránh nhầm với thư mục IT4.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -X utf8 -m src.replay
.\.venv\Scripts\python.exe -X utf8 -m src.replay --nghi 0.1 --seed 0
.\.venv\Scripts\python.exe -X utf8 -m src.replay --nghi 0.2 --seed 0
```

Đọc outputs/logs/w2_mau_0pct_seed0/bao_cao.json. Mỗi cặp tỷ lệ nghỉ và seed dùng thư mục riêng. Chạy lại cùng cặp sẽ thay kết quả cũ để tránh đếm trùng. dot.jsonl có một dòng mỗi đợt, ngoai_le.jsonl lưu các sự kiện của đợt. Không đẩy thư mục outputs lên Git.

## Cách kiểm tra bằng tay

Mở dot.jsonl, so sánh ton_cuoi của dòng thứ tư với ton_dau của dòng thứ năm. Đây là bước chuyển từ đêm 02/07 sang sáng 03/07. Mỗi đợt phải thỏa số mới + tồn đầu = số giao + tồn cuối + số cách ly mới. Đơn còn tồn tăng số lần dời một lần mỗi đợt. Không cộng tồn cuối của tất cả các đợt để tính số đơn tồn cuối kỳ.

Kết quả tham khảo trên môi trường phát triển với seed 0 và bộ chia tạm

| Tỷ lệ nghỉ yêu cầu | Đầu vào | Đã giao mô phỏng | Tồn cuối kỳ | Cách ly | Chưa đến đợt |
|---|---:|---:|---:|---:|---:|
| 0% | 776 | 294 | 482 | 0 | 0 |
| 10% | 776 | 273 | 503 | 0 | 0 |
| 20% | 776 | 260 | 516 | 0 | 0 |

Đây là số kiểm tra luồng, không dùng làm kết luận hiệu quả. Chỉ số so_don_tre chỉ tính trong số đã giao. Đơn tồn không được coi là giao đúng hạn. Tỷ lệ nghỉ được làm tròn theo số người thực sự có mặt. Kịch bản nghỉ mới mô phỏng thay đổi nhân sự từ 12 giờ, chưa đo mức xáo trộn.

## Quy ước tạm cho bộ dữ liệu mẫu

- 387 đơn ngày 01/07 dùng hiệu chỉnh thử. 776 đơn ngày 02 và 03/07 chạy lại. Năm 2000 chỉ giúp xử lý cột thời gian không có năm. Hạn giao bằng giờ nhận cộng 3 giờ.
- Một khu duy nhất, mã 1. Các đợt lúc 09, 12, 17, 19 giờ là lựa chọn tạm. Đợt cuối quay về trước hoặc đúng 21 giờ. Đơn mới sau 19 giờ chờ sáng hôm sau, cuối kỳ được ghi riêng nếu chưa đến đợt.
- Trạm lấy trung vị GPS lúc nhận đơn. Q lấy phân vị 95 làm tròn lên. Hồi quy các cặp giao liên tiếp có chênh thời gian dương trong cùng nhóm shipper và đợt. Tốc độ hiệu dụng khoảng 1,71 km/h và thời gian phục vụ khoảng 10,67 phút/đơn. Mẫu một ngày có thể lẫn thời gian chờ dẫn tới tồn cao. Thay bằng tham số TN trước đánh giá.
- Xác suất tạm là tỷ lệ trễ lịch sử AOI ngày 01/07. Với AOI chưa có lịch sử, bản thử lấy tỷ lệ của trạm làm đầu vào, không thay đổi quy tắc cách ly trong ngoai_le.py khi cả hai nguồn đều thiếu. Không dùng thời điểm giao thật của ngày chạy để điều phối.
- Chọn theo sức chứa và ưu tiên rồi thử ngẫu nhiên shipper còn khả năng quay về đúng hạn. Kết quả có thể chưa tận dụng hết năng lực. Khi truyền bo_giai, W2 dùng phương án tham lam dự phòng nếu nhận TimeoutError. TN cần chuyển mã hết giờ của bộ giải thành ngoại lệ tương ứng. Không tự động gọi hàm chưa triển khai của TN.
- Trước khi đánh giá chính thức cần bản đồ nhiều khu, số shipper từng khu, dự báo, lịch đợt, thuật toán chia và bộ đánh giá của TN. Chưa nối main.py. Chạy bằng python -m src.replay.

## Bàn giao W1

Đọc JSON một lần rồi dùng lay_ket_qua trong src.replay để lấy đúng các khóa KetQuaDot. Ví dụ gọi lay_ket_qua(bao_cao, "07-02", 1, 1) cho ngày 2 tháng 7, đợt 1, khu 1. Mã đơn dạng chuỗi. Hàm báo KeyError nếu không có đợt yêu cầu.

## Ghi chú Vibe Coding

Phần bổ sung dùng ChatGPT theo yêu cầu tiếp tục phần W2. Prompt nguyên văn là “tiếp”, nằm cùng phần mô tả ngữ cảnh ngay trên mã mới. Logic chi tiết dựa vào tài liệu của nhóm và trao đổi về đơn tồn, kiểm thử, ghi nhật ký. Các thông số tạm cần được nhóm xác nhận.
