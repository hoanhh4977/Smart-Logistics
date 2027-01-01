# Sườn slide báo cáo Chương 1

> [AI] Prompt: "viết lại bố cục slide theo nhận xét của thầy rồi hẳn làm slide"; "sửa lại hết sao cho khớp với đặc tả" — Claude (Opus 5.5), yêu cầu của TN.

File slide: `SMART_LOGISTICS_NHOM04_Chuong1.pptx` (22 slide chính, 5 slide dự phòng). Nguồn số liệu: [De_tai_Smart_Logistics.md](De_tai_Smart_Logistics.md) (dữ liệu GHN Tân Bình, tập train 01/06–31/08). Thời lượng: 12–15 phút.

## Góp ý của thầy và slide tương ứng

| # | Góp ý | Slide |
|---|---|---|
| 1 | Trình bày theo thứ tự: hiện trạng → vấn đề → chi phí → chọn giải pháp | Phần A–D (slide 3–16) |
| 2 | Sơ đồ chuỗi giao hàng đặt sau phần chọn giải pháp | 17 |
| 3 | Một shipper giao nhiều đơn không có nghĩa là giao trễ | 9 |
| 4 | Nhiều đơn giao cùng một nhà chỉ dừng một lần | 9 |
| 5 | Dựa vào số đơn trong ngày để phân cụm: có 5 cụm thì điều 5 shipper; bản đồ quanh trạm, phân bố đều | 14 |
| 6 | Chỉ chọn 1 trạm | 4 (trạm Tân Bình) |
| 7 | Thuật toán: A*, Dijkstra, Euler, GMM, bản đồ OSM, K-fold | 15 |

## Quy ước soạn
- Tiêu đề là câu kết luận. Mỗi slide một ý, tối đa 3 dòng chữ.
- Mọi con số phải có trong đặc tả hoặc notebook. Chưa có số thì ghi "[cần số – TN chạy]", không tự đặt.
- Phần nói chi tiết để trong ghi chú thuyết trình.

---

## Mở đầu
| # | Tiêu đề | Nội dung | Hình / bố cục |
|---|---|---|---|
| 1 | Tên đề tài | Tên đề tài, nhóm 04, GVHD, ngày báo cáo | Trang bìa |
| 2 | Chương 1 trả lời: hiện trạng ra sao, vấn đề gì, tốn bao nhiêu, giải quyết thế nào | Mục lục 6 phần A–F | Thẻ mục lục |

## A. Hiện trạng thực tế (1.1)
| # | Tiêu đề | Nội dung | Hình / bố cục |
|---|---|---|---|
| 3 | Hiện trạng chặng cuối ở Việt Nam: đơn tăng nhanh nhưng chi phí logistics còn cao | Thương mại điện tử 2025 khoảng 31 tỷ USD, tăng trên 25%, khoảng 10% bán lẻ (Bộ Công Thương). Chi phí logistics 16–17% GDP so với thế giới 10,6–11,6%; mục tiêu 12–15% vào 2035 (QĐ 2229/QĐ-TTg). Chặng cuối là điểm nghẽn (Tạp chí Công Thương) → xét trường hợp trạm GHN Tân Bình | 3 thẻ số liệu và dải kết nối |
| 4 | Trạm Tân Bình mỗi ngày giao khoảng 327 đơn với khoảng 12 shipper | 1 trạm GHN, 8 khu R01–R08 cách trạm 1,4–6,2 km, khoảng 450 AOI. Mỗi ngày 327 đơn (126–620), 12,3 shipper (6–18), tỷ lệ trễ 20,7% | Bản đồ trạm và các AOI tô theo khu [cần hình – TN chạy] |
| 5 | Đề tài xét từ lúc shipper nhận hàng ở trạm đến lúc giao xong | Bắt đầu: `accept_time`, kết thúc: `delivery_time`. Làm: chia khu, chia đơn, dự báo trễ. Không làm: GPS/ETA, cứu hộ, POD, báo khách | Sơ đồ phạm vi |
| 6 | Hiện tại: đơn gán cứng theo AOI, shipper tự xếp lộ trình | Quản lý trạm chia khu theo kinh nghiệm; đơn thuộc AOI nào giao cho shipper đó, không cân tải theo ngày; shipper tự chọn thứ tự giao; chỉ biết trễ sau khi đã trễ | BPMN AS-IS |

## B. Vấn đề ở hiện tại (1.2)
| # | Tiêu đề | Nội dung | Hình / bố cục |
|---|---|---|---|
| 7 | Mỗi ngày khoảng 68 đơn giao trễ, khu R06 trễ gấp 2,8 lần khu R04 | Tỷ lệ trễ chung 20,7% (hạn 4 giờ). R06 34,7%, R04 12,5%. Số đơn mỗi ngày dao động 126–620, số shipper 6–18 | Biểu đồ cột 8 khu |
| 8 | Nguyên nhân 1: đơn càng về cuối chuyến càng dễ trễ | Đơn thứ 1–3 trễ 3,8%, thứ 11–15 trễ 33,1%, từ thứ 15 trở đi trễ 75,5% | Biểu đồ cột |
| 9 | Nguyên nhân 2: giao nhiều đơn chưa chắc trễ, tải tính theo điểm dừng | Khu R04: 21,7% đơn thuộc shipper "quá tải" (hơn 14 đơn/đợt) nhưng chỉ trễ 13,0%, ngang đơn không quá tải, vì đơn gần nhau, gần trạm; R06: cũng 21,7% quá tải nhưng trễ 45,5% vì đơn xa, rải rác. Đơn trùng toạ độ GPS chỉ dừng 1 lần: tải = số điểm dừng + quãng đường | 2 thẻ R04/R06, hình 3 đơn → 1 lần dừng, công thức thời gian chuyến. Tỷ lệ đơn trùng toạ độ: 1,9% (train, notebook 07) |
| 10 | Nguyên nhân 3: một số shipper bị dồn đơn ở khu xa, ở đó trễ tăng rõ | R06: trễ 42,7% so với 31,2%. R02: 26,3% đơn rơi vào shipper quá tải, trễ 36,9% so với 22,6% | Biểu đồ cột nhóm |
| 11 | Nguyên nhân gốc: cách chia đơn và xếp lộ trình | Khoảng cách và khu chỉ giải thích khoảng 4% biến thiên của trễ; phần còn lại đến từ cách điều phối | Bảng: có căn cứ / cần kiểm chứng / phạm vi xử lý |

## C. Chi phí của hiện trạng (1.2)
| # | Tiêu đề | Nội dung | Hình / bố cục |
|---|---|---|---|
| 12 | Giao trễ tốn khoảng 1,4 triệu ₫/ngày, chưa kể mất khách | Chi phí trễ quy đổi: 68 × 21.000 ₫ ≈ 1,43 tr/ngày ≈ 521 tr/năm. Uy tín: khoảng 285 người nhận/tháng có nguy cơ bỏ đi. Số shipper cần: ước lượng sơ bộ từ 12 xuống khoảng 11 người/ngày, số chính thức từ KB4 | 3 thẻ |

## D. Chọn giải pháp (1.3)
| # | Tiêu đề | Nội dung | Hình / bố cục |
|---|---|---|---|
| 13 | So sánh 3 hướng, chọn tối ưu hoá điều phối có dự báo | (a) Thuê thêm shipper: tốn tiền, không sửa thứ tự giao. (b) Chia lại khu thủ công: không theo kịp lượng đơn mỗi ngày. (c) **Ghép chuyến theo đơn trong ngày + tối ưu lộ trình + dự báo trễ**: dùng dữ liệu sẵn có, không tốn thêm người → chọn (c) | Bảng 3 hướng, (c) tô nổi |
| 14 | Ý tưởng: số chuyến = số shipper cần điều trong đợt | (1) Lấy đơn đã về trạm, gộp đơn trùng toạ độ GPS thành điểm dừng. (2) Xếp ưu tiên: đơn sắp hết hạn và nguy cơ trễ cao trước. (3) Ghép các điểm dừng thành chuyến bằng Clarke–Wright, không vượt sức chứa, thời lượng chuyến và hạn giao; còn bao nhiêu chuyến thì cần bấy nhiêu shipper. (4) Mỗi chuyến 1 shipper, xếp lộ trình ngắn nhất | 4 bước và hình minh hoạ 5 chuyến quanh trạm |
| 15 | Mỗi bước dùng một thuật toán phù hợp | Bảng công cụ bên dưới | Bảng |
| 16 | Kiến trúc: tối ưu hai tầng (khu theo tháng, chuyến theo đợt) có dự báo trễ | Tầng A: chia khu và số shipper mỗi khu theo tháng. Tầng B: ghép chuyến và xếp lộ trình mỗi đợt. Dự báo `p_o` làm đầu vào cho B | Hình kiến trúc |

**Bảng công cụ (slide 15)**

| Bước | Thuật toán | Vai trò | Ghi chú |
|---|---|---|---|
| Bản đồ giả lập | **OSM** (`osmnx`) | Mạng đường thật quận Tân Bình, gốc là trạm; tính khoảng cách và mô phỏng shipper chạy trên web demo | Đặc tả mục 6.8 |
| Đường đi giữa 2 điểm | **Dijkstra**, **A\*** | Khoảng cách theo đường thật | A* cho cùng kết quả, nhanh hơn khi tìm từng cặp điểm |
| Số shipper mỗi khu | Vét cạn, đếm bằng công thức chia kẹo **Euler** | Chọn cách chia tốt nhất trong mọi cách | `C(K−1, Z−1)` cách, đặc tả mục 6.3 |
| Ghép điểm dừng thành chuyến | **Clarke–Wright** (phương pháp chính), so sánh GMM và K-means có trọng số | Ghép dần cặp tiết kiệm nhiều km nhất, giữ hạn giao | Trễ ít nhất trên validation: 6,7%, K-means 9,3%, GMM 9,6% |
| Thứ tự giao | TSP bằng OR-Tools | Lộ trình ngắn nhất mỗi shipper | |
| Dự báo nguy cơ trễ | LightGBM/CatBoost + **K-fold theo thời gian** | Ước lượng `p_o`, đánh giá ổn định | Không xáo trộn dữ liệu |

## E. Chuỗi giao hàng và quy trình đề xuất (1.4)
| # | Tiêu đề | Nội dung | Hình / bố cục |
|---|---|---|---|
| 17 | Giải pháp nằm ở khâu trạm → shipper trong chuỗi giao hàng | Đơn hàng → trạm → **phân khu, ghép chuyến, xếp lộ trình** → shipper → khách | Sơ đồ chuỗi giao hàng |
| 18 | Quy trình đề xuất: hệ thống đề xuất, quản lý trạm duyệt | BPMN TO-BE | BPMN |
| 19 | AS-IS và TO-BE khác nhau ở 3 điểm | Chia đơn, đơn tồn, ngoại lệ | Bảng so sánh |

## F. Mục tiêu và chỉ số (1.5)
| # | Tiêu đề | Nội dung | Hình / bố cục |
|---|---|---|---|
| 20 | Hạn giao 4 giờ là chỉ tiêu nội bộ của nhóm | `h_o = accept_time + 4 giờ`; bảng 2h/3h/4h (57,3% / 34,4% / 20,7%) | Công thức và bảng |
| 21 | Đo bằng tỷ lệ trễ, kèm số shipper cần, km, độ đều tải | Chính: tỷ lệ trễ. Phụ: số shipper cần thiết (KB4), tổng km theo đường thật, CV tải theo điểm dừng, đơn dời. Tiêu chí chấp nhận 4 nhóm | Bảng chỉ số và thẻ tiêu chí |
| 22 | Cảm ơn | | |

## Slide dự phòng (23–27)
- 23. Độ nhạy hạn giao theo từng khu (2h/3h/4h, trung vị, P90).
- 24. Chỉ số dự báo và kiểm định bộ đánh giá.
- 25. Mô hình phân cấp không gian 3 tầng (thành phố → trạm → AOI).
- 26. Kết quả sơ bộ Bài toán A.
- 27. Trách nhiệm từng thành viên.

## Câu thầy có thể hỏi
- **Nhiều đơn cùng một nhà thì sao?** → Slide 9: đơn trùng toạ độ GPS (cùng shipper, cùng chuyến) gộp thành 1 điểm dừng; tải và thời gian giao tính theo điểm dừng.
- **Sao biết cần mấy shipper?** → Slide 14 (số chuyến còn lại sau khi ghép) và KB4 (đường cong tỷ lệ trễ theo số shipper).
- **Euler dùng ở đâu?** → Công thức chia kẹo, đếm số cách chia shipper cho khu. Đường đi Euler (qua mọi cạnh) hợp với thu gom rác, không hợp giao đến từng điểm, nên tìm đường dùng Dijkstra/A* và TSP.
- **Sao không dùng GMM làm phương pháp chính?** → Nhóm đã chạy cả hai trên validation: Clarke–Wright trễ 6,7% và đi 1,48 km/đơn; GMM trễ 9,6% và 1,72 km/đơn; K-means 9,3% và 1,69 km/đơn. Số chuyến vẫn bằng số shipper cần điều. GMM và K-means giữ lại để so sánh.
- **OSM dùng làm gì?** → Tính khoảng cách theo đường thật và mô phỏng shipper di chuyển trên web demo.
- **Sao không xáo trộn K-fold?** → Dữ liệu theo thời gian; xáo trộn sẽ dùng tương lai để đoán quá khứ (rò rỉ).

## Còn cần trước khi báo cáo
1. **TN chạy:** notebook 07 (tỷ lệ đơn trùng toạ độ GPS) cho slide 9; bản đồ trạm và AOI cho slide 4.
2. **Hình:** kiến trúc giải pháp (`figures/hinh_1_3_kien_truc.drawio`) ghi đúng GHN, hạn 4 giờ.
