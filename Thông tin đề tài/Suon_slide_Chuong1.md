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
| 4 | Trạm Tân Bình mỗi ngày giao khoảng 323 đơn với 12–13 shipper | 1 trạm GHN, 8 khu R01–R08 cách trạm 1,4–6,2 km, khoảng 450 AOI. Mỗi ngày 323 đơn (220–620), 12,6 shipper (8–17), tỷ lệ trễ 20,7% | Bản đồ các AOI: [ban_do_khu_tramTB.png](../figures/ban_do_khu_tramTB.png) (notebook 06), nửa trái tô theo shipper giao nhiều nhất |
| 5 | Đề tài xét từ lúc shipper nhận hàng ở trạm đến lúc giao xong | Bắt đầu: `accept_time`, kết thúc: `delivery_time`. Làm: chia khu, chia đơn, dự báo trễ. Không làm: GPS/ETA, cứu hộ, POD, báo khách | Sơ đồ phạm vi |
| 6 | Hiện tại: đơn của mỗi AOI phần lớn về một shipper quen, shipper tự xếp lộ trình | Các shipper quen giao 64% số đơn. Ranh giới khu không chặt: mỗi shipper đi trung bình 3 trong 8 khu mỗi ngày. Không cân tải theo ngày; shipper tự chọn thứ tự giao; chỉ biết trễ sau khi đã trễ | BPMN AS-IS |

## B. Vấn đề ở hiện tại (1.2)
| # | Tiêu đề | Nội dung | Hình / bố cục |
|---|---|---|---|
| 7 | Mỗi ngày khoảng 67 đơn giao trễ, khu R06 trễ gấp 2,8 lần khu R04 | Tỷ lệ trễ chung 20,7% (hạn 4 giờ). R06 34,7%, R04 12,5%. Số đơn mỗi ngày dao động 220–620, số shipper 8–17 | Biểu đồ cột 8 khu |
| 8 | Nguyên nhân 1: đơn càng về cuối chuyến càng dễ trễ | Chuyến từ 6 đơn: đơn thứ 1–3 trễ 3,8%, thứ 11–15 trễ 33,1%, từ thứ 16 trở đi trễ 75,5%. Một shipper giao kịp khoảng 14 đơn trong 4 giờ | Biểu đồ cột |
| 9 | Nguyên nhân 2: giao nhiều đơn chưa chắc trễ, tải tính theo điểm dừng | Khu R04: 21,7% đơn thuộc shipper "quá tải" (hơn 14 đơn/đợt) nhưng chỉ trễ 13,0%, ngang đơn không quá tải (13,3%), vì đơn gần nhau, gần trạm; R06: cũng 21,7% quá tải nhưng trễ 45,5% vì đơn xa, rải rác. Đơn trùng toạ độ GPS chỉ dừng 1 lần: tải = số điểm dừng + quãng đường | 2 thẻ R04/R06, hình 3 đơn → 1 lần dừng, công thức thời gian chuyến. Tỷ lệ đơn trùng toạ độ: 1,9% (train, notebook 07) |
| 10 | Nguyên nhân 3: một số shipper bị dồn đơn, ở khu R06 và R02 trễ tăng rõ | Hai đợt đầu ngày. R06: 21,7% đơn rơi vào shipper quá tải, trễ 45,5% so với 34,4% ở đơn không quá tải. R02: 11,2% đơn, trễ 36,4% so với 25,1% | Biểu đồ cột nhóm |
| 11 | Nguyên nhân gốc: cách chia đơn và xếp lộ trình | Khoảng cách và khu chỉ giải thích khoảng 4% biến thiên của trễ; phần còn lại đến từ cách điều phối | Bảng: có căn cứ / cần kiểm chứng / phạm vi xử lý |

## C. Chi phí của hiện trạng (1.2)
| # | Tiêu đề | Nội dung | Hình / bố cục |
|---|---|---|---|
| 12 | Giao trễ tốn khoảng 1,4 triệu ₫/ngày, chưa kể mất khách | Chi phí trễ quy đổi: 67 × 21.000 ₫ ≈ 1,41 tr/ngày ≈ 514 tr/năm. Uy tín: khoảng 281 người nhận/tháng có nguy cơ bỏ đi. Số shipper cần: ước lượng sơ bộ từ 12,6 xuống khoảng 11,5 người/ngày, số chính thức từ KB4 | 3 thẻ |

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
| Bản đồ giả lập | **OSM** (`osmnx`) | Mạng đường thật của vùng trạm phục vụ (rộng hơn quận Tân Bình); kiểm tra độ nhạy theo đường thật, vẽ lộ trình và mô phỏng shipper chạy trên web demo | Kết quả chính tính bằng đường chim bay, đặc tả mục 6.8 |
| Đường đi giữa 2 điểm | **Dijkstra**, **A\*** | Khoảng cách theo đường thật | A* cho cùng kết quả, nhanh hơn khi tìm từng cặp điểm |
| Số shipper mỗi khu | Vét cạn, đếm bằng công thức chia kẹo **Euler** | Chọn cách chia tốt nhất trong mọi cách | `C(K−1, Z−1)` cách, đặc tả mục 6.3 |
| Ghép điểm dừng thành chuyến | **Clarke–Wright** (phương pháp chính), so sánh GMM và K-means có trọng số | Ghép dần cặp tiết kiệm nhiều km nhất, giữ hạn giao | Trễ ít nhất trên validation: 6,7%, K-means 9,3%, GMM 9,6% |
| Thứ tự giao | TSP bằng OR-Tools | Lộ trình ngắn nhất mỗi shipper | |
| Dự báo nguy cơ trễ | LightGBM + **K-fold theo thời gian** | Ước lượng `p_o`, đánh giá ổn định | Không xáo trộn dữ liệu |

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
| 21 | Đo bằng tỷ lệ trễ, kèm số shipper cần, km, độ đều tải | Chính: tỷ lệ trễ. Phụ: số shipper cần thiết (KB4), tổng km, CV tải theo điểm dừng, đơn dời. Tiêu chí chấp nhận 4 nhóm | Bảng chỉ số và thẻ tiêu chí |
| 22 | Cảm ơn | | |

## Slide dự phòng (23–27)
- 23. Độ nhạy hạn giao theo từng khu (2h/3h/4h, trung vị, P90).
- 24. Chỉ số dự báo và kiểm định bộ đánh giá.
- 25. Mô hình phân cấp không gian 3 tầng (thành phố → trạm → AOI).
- 26. Kết quả sơ bộ Bài toán A.
- 27. Trách nhiệm từng thành viên.

## Câu thầy có thể hỏi
- **Nhiều đơn cùng một nhà thì sao?** → Slide 9: đơn trùng toạ độ GPS (cùng shipper, cùng chuyến) gộp thành 1 điểm dừng; tải và thời gian giao tính theo điểm dừng.
- **Sao biết cần mấy shipper?** → Mỗi đợt: số chuyến còn lại sau khi ghép (slide 14). Cả ngày: KB4. Để trễ không nhiều hơn cách làm hiện nay (17,6% trên tập test), cần tối đa 10 shipper/ngày nếu họ có mặt cả ngày, 11 nếu chỉ giờ vào ca theo nhật ký, 13 nếu cả giờ vào và ra ca theo nhật ký; hiện nay trung bình 11,9 người.
- **Euler dùng ở đâu?** → Công thức chia kẹo, đếm số cách chia shipper cho khu. Đường đi Euler (qua mọi cạnh) hợp với thu gom rác, không hợp giao đến từng điểm, nên tìm đường dùng Dijkstra/A* và TSP.
- **Sao không dùng GMM làm phương pháp chính?** → Nhóm đã chạy cả hai trên validation: Clarke–Wright trễ 6,7% và đi 1,48 km/đơn; GMM trễ 9,6% và 1,72 km/đơn; K-means 9,3% và 1,69 km/đơn. Số chuyến vẫn bằng số shipper cần điều. GMM và K-means giữ lại để so sánh.
- **OSM dùng làm gì?** → Kiểm tra độ nhạy theo đường thật, vẽ lộ trình và mô phỏng shipper di chuyển trên web demo. Các bảng kết quả chính dùng đường chim bay, vì tốc độ `v` ước lượng trên đường chim bay nên đã gồm độ vòng của đường. Khi chạy bằng đường thật, tỷ lệ trễ tăng 0,7–1,3 điểm % nhưng thứ hạng các phương án không đổi.
- **Sao không xáo trộn K-fold?** → Dữ liệu theo thời gian; xáo trộn sẽ dùng tương lai để đoán quá khứ (rò rỉ).

## Còn cần trước khi dùng lại slide
Số liệu và hình cho slide 4, 9 đã có (notebook 06, 07). Còn hai việc:

1. **Hình** kiến trúc giải pháp (`figures/hinh_1_3_kien_truc.drawio`, `.png`): vẫn ghi dữ liệu, số trạm và hạn 3 giờ cũ; sửa thành GHN Tân Bình, 1 trạm, hạn 4 giờ.
2. **File slide** (bản 02/01/2027) còn số và cách nói cũ:

| Slide | Đang ghi | Sửa thành |
|---|---|---|
| 4 | 327 đơn (126–620), 12,3 shipper (6–18), 68 đơn trễ | 323 đơn (220–620), 12,6 shipper (8–17), 67 đơn trễ |
| 6, 25 | Trong hình: "Gán đơn cố định theo AOI", "Shipper cố định" | Phần lớn đơn của AOI về shipper quen (64%) |
| 7 | 126–620 đơn, 6–18 shipper | 220–620 đơn, 8–17 shipper |
| 8 | Giao kịp khoảng 10 đơn trong 4 giờ; cột "Đơn 15+" | Khoảng 14 đơn; "Đơn 16 trở đi" |
| 9 | R04: 39,7% đơn quá tải, trễ 11,9%. R06: 48,6%, trễ 42,7%. Quá tải là hơn 10 đơn/đợt | R04: 21,7%, trễ 13,0%. R06: 21,7%, trễ 45,5%. Quá tải là hơn 14 đơn/đợt |
| 10 | R06: 48,6% đơn quá tải, trễ 42,7% so với 31,2%. R02: 26,3%, trễ 36,9% so với 22,6% | R06: 21,7%, trễ 45,5% so với 34,4%. R02: 11,2%, trễ 36,4% so với 25,1% |
| 11 | Đơn thứ 15+ trễ 75,5% | Từ đơn thứ 16 |
| 12 | 68 đơn; 1,43 tr/ngày; 42,8 tr/tháng; 521 tr/năm; 2.040 và 285 người/tháng; 12 → 11 shipper (10,8–11,6) | 67 đơn; 1,41; 42,2; 514; 2.010 và 281 người/tháng; 12,6 → 11,5 shipper (11,1–11,8) |
| 13 | 126–620 đơn; (c) "Phân cụm theo đơn trong ngày" | 220–620 đơn; "Ghép chuyến theo đơn trong ngày" |
| 14 | Số cụm = số shipper, chia cụm bằng GMM | Nội dung slide 14 ở phần D |
| 15 | GMM là phương pháp chính, Clarke–Wright là đối chứng, LightGBM/CatBoost | Bảng công cụ ở phần D |
| 19 | AS-IS "Gán cứng theo AOI"; TO-BE "Phân cụm cân tải" | "Phần lớn về shipper quen của AOI"; "Ghép chuyến Clarke–Wright, ưu tiên đơn gấp" |
| 20, 23 | R06 trễ nhất ở cả ba mốc hạn giao | Ở mốc 2 giờ R02 và R06 ngang nhau (73,4%) |
| 21, 27 | `Hw` | `H` |
| 23 | Trung vị và P90 tính trên tháng 6–10 nhưng ghi "tập train" | Tập train (giờ): R06 3,02 / 13,53; R02 2,89 / 7,14; R05 2,45 / 6,65; R03 2,50 / 10,88; R04 1,45 / 4,75; cả trạm 2,28 / 7,02 |
| 24 | Dự báo phải hơn "mô hình hằng số" | Hơn đối chứng theo AOI |
| 26 | Chưa chốt `Z`, bài toán B chưa xong | `Z = 2` (notebook 06); bài toán B đã có kết quả (notebook 09, 10) |
