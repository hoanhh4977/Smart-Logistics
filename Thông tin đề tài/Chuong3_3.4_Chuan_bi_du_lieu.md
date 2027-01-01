# 3.4. Chuẩn bị dữ liệu

*Người viết: TN. Nguồn số liệu: notebook 02 (làm sạch), 03 (tham số), 05 (hạn giao), 07 (điểm dừng), 09 (tham số bài toán B). Mọi số liệu trong mục này chạy lại được bằng các notebook đó.*

## 3.4.1. Nguồn dữ liệu

Nhóm dùng bộ dữ liệu `vn_lastmile_tanbinh` trên Hugging Face: nhật ký giao hàng chặng cuối thật của Giao Hàng Nhanh tại trạm Tân Bình (TP.HCM). File dùng là `orders_delivery.csv`, gồm 97.630 dòng và 17 cột. Mỗi dòng là một đơn, có mã đơn, khu vực (`region_id`, 8 giá trị R01–R08), mã shipper, toạ độ điểm giao, mã và loại AOI, thời điểm nhận (`accept_time`) và giao (`delivery_time`), toạ độ GPS lúc nhận và lúc giao. Từ điển dữ liệu đầy đủ nằm trong `Tu_dien_du_lieu.md`.

Thời điểm trong dữ liệu có dạng `MM-DD HH:MM:SS`, không có năm. Chương trình gắn một năm nhuận cố định (2000) để đọc được ngày 29/02. Năm này không ảnh hưởng đến kết quả vì mọi phép tính chỉ dùng khoảng cách thời gian.

Dữ liệu chỉ có **một trạm**. Điểm GPS lúc nhận hàng trùng nhau giữa mọi `region_id`, và 27/43 shipper giao đủ cả 8 khu vực. Vì vậy `region_id` (đổi tên thành `khu_goc`) chỉ là nhãn khu vực địa lý, không phải trạm riêng. Đơn vị không gian của bài toán A là AOI (450 AOI).

## 3.4.2. Chia tập theo thời gian, rồi mới làm sạch

Theo yêu cầu của giảng viên, dữ liệu được **chia tập trước khi làm sạch**. Mọi tham số làm sạch (ví dụ tâm thành phố để loại toạ độ sai) chỉ học trên tập train, rồi áp dụng cùng một quy tắc cho cả ba tập.

| Tập | Thời gian | Vai trò |
|---|---|---|
| Train | 01/06–31/08 (92 ngày) | Ước lượng tham số, huấn luyện mô hình dự báo, thiết kế bản đồ khu |
| Validation | tháng 9 (29 ngày) | Kiểm định bộ đánh giá, chọn phương pháp ghép chuyến và siêu tham số (H, hiệu chỉnh xác suất) |
| Test | tháng 10 (31 ngày) | Đánh giá cuối, không dùng để chọn phương pháp hay tham số |

Dữ liệu tháng 3–5 và tháng 11 chỉ dùng cho phân tích khám phá (notebook 01). Chia theo thời gian, không xáo trộn, để mô hình không "nhìn thấy tương lai".

## 3.4.3. Làm sạch

| Bước | Train | Val | Test |
|---|---|---|---|
| Sau khi chia tập | 33.067 | 10.630 | 11.562 |
| Bỏ đơn thiếu `courier_id` | −381 | −132 | −127 |
| Bỏ đơn thiếu `aoi_id` | −1.633 | −531 | −591 |
| Bỏ đơn thiếu thời điểm giao | −935 | −316 | −300 |
| Bỏ đơn giao trước khi nhận | 0 | 0 | 0 |
| Bỏ đơn có toạ độ cách tâm thành phố quá 100 km | −372 | −93 | −82 |
| **Còn lại** | **29.746** | **9.558** | **10.462** |

Trước khi chia tập, chương trình bỏ 54 dòng trùng hoàn toàn và 153 dòng không đọc được ngày nhận. Tổng cộng còn **49.766 đơn**, khoảng 323–337 đơn mỗi ngày.

## 3.4.4. Hạn giao và nhãn trễ

Dữ liệu không có cột hạn giao, nên nhóm đặt hạn giao của mỗi đơn là

> `h_o = accept_time + 4 giờ`, và đơn **trễ** khi `delivery_time > h_o`.

Mốc 4 giờ được chọn vì thời gian giao thực tế của trạm khá dài: trung vị 2,3 giờ, P90 6,3 giờ. Với mốc 2 giờ, tỷ lệ trễ trên train là 57,3%. Với 3 giờ là 34,4%, với 4 giờ là 20,7% (notebook 05). Mốc 4 giờ cho một tỷ lệ trễ đủ nhỏ để có ý nghĩa như một chỉ tiêu vận hành, nhưng vẫn đủ lớn để mô hình và thuật toán có chỗ cải thiện. Đây là chỉ tiêu nhóm đặt ra, giảng viên đã đồng ý. Phân tích độ nhạy với mốc 3 giờ và 5 giờ được báo cáo ở Chương 4.

| Tập | Số đơn | Tỷ lệ trễ |
|---|---|---|
| Train | 29.746 | 20,7% |
| Validation | 9.558 | 22,7% |
| Test | 10.462 | 25,2% |

Tỷ lệ trễ tăng dần theo thời gian. Vì vậy mô hình dự báo được đánh giá bằng kiểm định chéo theo thời gian, và kết quả test được báo cáo riêng.

## 3.4.5. Trạm và số shipper

- **Vị trí trạm:** trung vị toạ độ GPS lúc shipper nhận hàng trên tập train: (10,8078; 106,6591).
- **Số shipper mỗi ngày `K_D`:** số mã shipper khác nhau giao đơn trong ngày. Trung bình 12,6 (train), 12,0 (val), 11,9 (test). Cả giai đoạn có 43 shipper khác nhau.
- **`K` của bài toán A:** trung vị `K_D` trên train, bằng 13.

## 3.4.6. Tham số vận hành ước lượng từ dữ liệu

**Tách chuyến.** Chuyến của một shipper trong ngày là chuỗi lần nhận hàng cách nhau không quá 30 phút. Giờ xuất phát là lần nhận muộn nhất trong chuyến, và thứ tự giao là thứ tự `delivery_time` thật.

**Tốc độ và thời gian phục vụ** (notebook 03). Với các cặp đơn giao liên tiếp trong cùng chuyến, hồi quy thời gian giữa hai lần giao theo khoảng cách chim bay (OLS, chỉ giữ cặp 0,05–5 km và dưới 120 phút):

> `phút = t_dv + khoảng_cách · 60 / v`, cho kết quả `v` = 14,8 km/h và `t_dv` = 9,6 phút/điểm dừng.

Biến thể này được chọn trong 8 biến thể (trung vị hoặc trung bình, ngưỡng 60 hoặc 120 phút, chung hoặc riêng từng khu) vì cho chênh lệch tỷ lệ trễ theo khu nhỏ nhất trên val. `v` tính trên đường chim bay, nên đã gộp độ vòng của đường phố. Notebook 11 đo được hệ số đường vòng `ρ` trên bản đồ OSM để kiểm tra lại.

**Các tham số của bài toán B** (ở mức trạm, notebook 09):

| Tham số | Giá trị | Cách có |
|---|---|---|
| Đợt gốc | 08:00, 09:15, 14:45 | Phân vị giờ xuất phát các chuyến thật (mỗi shipper-ngày có trung vị 3 chuyến); thêm đợt phụ mỗi giờ trong đợt dài |
| `t_cho(w)` | 9,9 / 13,0 / 9,1 phút | Trung vị phần thời gian chặng đầu không giải thích được bằng `t_dv` và quãng đường, theo đợt |
| `Q` | 22 đơn/chuyến | Phân vị 95 số đơn mỗi chuyến thật |
| `H` | 360 phút | Chọn trên val (lưới 240/300/360); riêng Clarke–Wright nguyên bản tốt nhất ở 240 phút |
| `λ` | 0,03 đơn trễ/km | Chỉ dùng cho hai phương án so sánh GMM và K-means, khi chọn số cụm; chọn trên val (lưới 0,03/0,1/0,3) |

Notebook 03 ước lượng đợt và `Q` riêng cho từng `khu_goc` (6 đợt, `Q` 7–17). Con số đó đếm một chuyến đi qua nhiều khu thành nhiều chuyến. Bài toán B làm trên các khu của bài toán A, không theo `khu_goc`, nên dùng chuyến nguyên vẹn ở mức trạm.

## 3.4.7. Điểm dừng

Theo góp ý của giảng viên, nhiều đơn cùng một địa chỉ chỉ tốn một lần dừng. Đơn cùng toạ độ (làm tròn 4 chữ số thập phân, khoảng 11 m) được gộp thành một **điểm dừng**. Thời gian phục vụ `t_dv` tính một lần cho mỗi điểm dừng (notebook 07).

| Ngưỡng làm tròn | Đơn trùng điểm dừng (train) | Số lần dừng giảm |
|---|---|---|
| 5 chữ số (≈ 1 m) | 0,0% | 0,0% |
| **4 chữ số (≈ 11 m, chọn)** | **1,9%** | **1,0%** |
| 3 chữ số (≈ 110 m, tham khảo) | 16,8% | 9,8% |

Ở trạm Tân Bình, tỷ lệ đơn trùng địa chỉ thấp (1,9%; cao nhất ở khu R04 với 3,5%). Việc gộp điểm dừng vì vậy không làm thay đổi nhiều kết quả, nhưng vẫn được giữ để mô hình đúng với thực tế. Độ nhạy theo ngưỡng 3 và 5 chữ số được báo cáo ở Chương 4.

## 3.4.8. Dữ liệu đầu ra của bước chuẩn bị

| File (trong `data/processed/`, không đẩy lên git) | Nội dung |
|---|---|
| `don.parquet` | 49.766 đơn đã làm sạch, có hạn giao, nhãn trễ, tập |
| `tram.csv`, `shipper_ngay.csv` | Vị trí trạm, `K`; số shipper mỗi ngày |
| `tham_so.json` | `v`, `t_dv`, đợt, `Q`, `t_cho` theo `khu_goc` (notebook 03) |
| `diem_dung.csv` | Thống kê điểm dừng theo khu và ngưỡng |
| `nguy_co_tre.parquet` | `p_o` của mọi đơn (notebook 08) |
| `tham_so_B.json` | Tham số bài toán B đã chọn trên val (notebook 09) |
