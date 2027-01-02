# Phân công nhóm (4 tuần: 15/12/2026 – 18/01/2027)

**Đề tài:** Phân vùng và điều phối shipper chặng cuối kết hợp dự báo nguy cơ giao trễ trong thương mại điện tử (dữ liệu thật của Giao Hàng Nhanh, trạm Tân Bình, TP.HCM)

**Nhóm:** 8 thành viên, chia 4 tổ:

| Tổ | Số người | Mã | Việc chính |
|---|---|---|---|
| Dữ liệu và thực nghiệm | 1 (IT) | **TN** (nhóm trưởng) | Dữ liệu, thuật toán bài toán A và B, mô hình dự báo, chạy toàn bộ thực nghiệm |
| Hệ thống và demo | 2 (IT) | **W1**, **W2** | Khung chạy lại theo đợt, xử lý ngoại lệ, web demo bản đồ (mô phỏng shipper trên OSM), kiểm thử, README |
| Cơ sở lý thuyết và hình minh họa | 3 (IT) | **LT1**, **LT2**, **LT3** | Lý thuyết phương pháp, đặc tả, mã giả, hình minh họa |
| Logistics | 2 (Logistics) | **L1**, **L2** | Hiện trạng (Việt Nam, trạm Tân Bình), chi phí, nghiệp vụ trạm, quy tắc hạn giao, phân tích kết quả, ghép báo cáo, slide |

**Tài liệu liên quan:**
- Khung báo cáo của thầy: [Yeu_cau_cua_thay.md](Yeu_cau_cua_thay.md)
- Đặc tả bài toán: [De_tai_Smart_Logistics.md](De_tai_Smart_Logistics.md)
- Sơ đồ tổng quan: [đặc tả](De_tai_Smart_Logistics.md), mục 2.4 (hình pipeline cho báo cáo do LT1 vẽ)
- Lịch và hạn chót: [Deadline.md](Deadline.md)
- Từ điển dữ liệu: [Tu_dien_du_lieu.md](Tu_dien_du_lieu.md)
- Sườn slide Chương 1 và góp ý của thầy: [Suon_slide_Chuong1.md](Suon_slide_Chuong1.md)
- Dữ liệu: `vn_lastmile_tanbinh` (Giao Hàng Nhanh, quận Tân Bình, 03–11/2026), file `data/vn_lastmile_tanbinh/vn_lastmile_tanbinh/orders_delivery.csv`; dữ liệu sạch ở `data/processed/`

**Ba thành phần của đề tài** (chi tiết ở đặc tả):

| Thành phần | Làm gì | Tần suất |
|---|---|---|
| **Bài toán A** | Chia vùng phục vụ của trạm thành các khu cân bằng tải (K-means có trọng số + MIP), phân số shipper cho từng khu bằng vét cạn (đếm bằng công thức chia kẹo Euler) | Theo tháng |
| **Dự báo** | Mô hình học máy cho xác suất trễ `p_o` của mỗi đơn khi trạm nhận đơn; đánh giá bằng K-fold theo thời gian | Mỗi đơn |
| **Bài toán B** | Gộp đơn trùng toạ độ GPS thành điểm dừng; xếp ưu tiên (đơn gấp, nguy cơ cao); ghép chuyến bằng thuật toán tiết kiệm Clarke–Wright, số chuyến `k_w` = số shipper điều trong đợt; xếp thứ tự giao (TSP). Kết quả chính tính bằng đường chim bay; khoảng cách đường thật trên bản đồ OSM (Dijkstra/A*) dùng để kiểm tra độ nhạy, vẽ lộ trình và cho web demo | Mỗi đợt giao |

**Dữ liệu:** `vn_lastmile_tanbinh` — dữ liệu thật của Giao Hàng Nhanh (trạm Tân Bình). Tham số vận hành được ước lượng từ dữ liệu. Phần duy nhất không có sẵn trong dữ liệu là **quy tắc hạn giao** (đặc tả mục 4.3).

---

## 1. Vai trò

| Mã | Họ tên | Ngành | Vai trò | Mục báo cáo chính |
|---|---|---|---|---|
| **TN** | Nguyễn Hoàng Anh | IT | **Nhóm trưởng.** Dữ liệu, thuật toán A và B, mô hình dự báo, bộ đánh giá, toàn bộ thực nghiệm; quản lý repo | 3.3, 3.4 |
| **W1** | Nguyễn Quách Nguyên Khang | IT | Web demo bản đồ (Streamlit), **mô phỏng shipper di chuyển trên bản đồ OSM**; định dạng tiểu luận, phụ lục | 4.2 |
| **W2** | Nguyễn Quang Trung Kiên | IT | Khung chạy lại theo đợt, xử lý ngoại lệ, ghi nhật ký, `main.py`; kiểm thử; README; ghép Chương 3 | 3.1, 3.2, 3.5 |
| **LT1** | Huỳnh Nguyễn Mỹ Huyền | IT | Lý thuyết bài toán phân vùng và đánh giá phản thực tế; đặc tả, thiết kế dữ liệu, đối chứng, kịch bản; hình pipeline | 2.1, 2.2, 2.4, 4.1 |
| **LT2** | Đỗ Hữu Huân | IT | Lý thuyết K-means và bài toán gán có ràng buộc, **định tuyến xe và Clarke–Wright**, GMM (phương án so sánh), TSP và OR-Tools, **Dijkstra/A* trên bản đồ OSM**, công thức chia kẹo Euler; phương pháp xử lý; viết kết quả định lượng | 2.3, 4.3 |
| **LT3** | Đinh Hồ Thống Nhất | IT | Lý thuyết dự báo và hiệu chỉnh xác suất, **K-fold theo thời gian**; chỉ số đánh giá; mã giả; hình luồng xử lý | 2.5 |
| **L1** | Châu Trung Hiếu | Logistics | **Hiện trạng Việt Nam và trạm Tân Bình**, nghiệp vụ trạm giao hàng (trạm, khu, AOI, shipper, điểm dừng), quy trình AS-IS và vấn đề, **chi phí của hiện trạng**, sơ đồ AS-IS và TO-BE; tổng quan tài liệu; **ghép báo cáo** | 1.1, 1.2, 1.4 |
| **L2** | Huỳnh Phạm Thảo Ngọc | Logistics | **Chọn giải pháp**, mục tiêu, chỉ số; **căn cứ cho quy tắc hạn giao và chi phí trễ**; đối chiếu tham số ước lượng với tài liệu; phân tích kết quả (gồm số shipper cần thiết); kết luận; slide | 1.3, 1.5, 4.4, Kết luận |

> Email và thông tin liên hệ: xem mục 12 của [đặc tả](De_tai_Smart_Logistics.md).

---

## 2. Công việc từng người

### TN (nhóm trưởng): Dữ liệu, thuật toán và thực nghiệm

**Dữ liệu** (đặc tả mục 4)
- Đọc `vn_lastmile_tanbinh` (Giao Hàng Nhanh, 1 trạm Tân Bình, 8 khu `khu_goc` R01–R08, 03–11/2026); chuẩn hóa tên cột; làm sạch (notebook 02).
- Quy tắc hạn giao: **giao trong 4 giờ** kể từ lúc nhận (đặc tả mục 4.3); gắn nhãn trễ; độ nhạy 2/3/4/5 giờ (notebook 05).
- Ước lượng từ dữ liệu: vị trí trạm, số shipper mỗi ngày, các đợt giao, `v`, `t_dv`, `Q`, khoảng chờ trước khi xuất phát `t_cho` (đặc tả mục 4.4, notebook 03).
- **Điểm dừng** (đặc tả mục 4.4): gộp đơn cùng shipper, cùng chuyến, trùng toạ độ GPS (khoảng 11 m); báo tỷ lệ đơn trùng và độ nhạy theo ngưỡng (notebook 07).
- Thống kê hiện trạng gửi L1: số đơn mỗi ngày, tỷ lệ trễ theo khu, AOI, giờ nhận; tải từng shipper; quan hệ giữa tải và trễ; số liệu cho phần chi phí (số đơn trễ mỗi ngày, ước lượng sơ bộ số shipper cần).
- Chia train (01/06–31/08), validation (tháng 9), test (tháng 10).

**Thuật toán và mô hình**

| Mức | Nội dung |
|---|---|
| **Bắt buộc** | **A:** K-means có trọng số + gán cân bằng tải (MIP) + phân bổ shipper bằng **vét cạn mọi cách chia, đếm bằng công thức chia kẹo Euler** `C(K−1, Z−1)` (đặc tả mục 6.3); đối chứng là khu thật (`khu_goc`) của GHN. **Dự báo:** đối chứng theo AOI, Logistic Regression, **LightGBM** (mô hình chọn), thử hiệu chỉnh xác suất, **K-fold theo thời gian** (`TimeSeriesSplit`, không xáo trộn; đặc tả mục 6.4). **B:** gộp điểm dừng; xếp ưu tiên theo hạn giao và `p_o`; **ghép chuyến bằng Clarke–Wright** (phương pháp chính), số chuyến `k_w` = số shipper cần điều trong đợt (không vượt số shipper có mặt); xếp thứ tự giao (TSP) bằng OR-Tools; so sánh với phân cụm GMM và K-means có trọng số; đối chứng là cách chia đơn thật (giữ nguyên, và chỉ xếp lại thứ tự giao), chia xoay vòng và Clarke–Wright nguyên bản (đặc tả mục 6.5). **Bản đồ:** dựng mạng đường của vùng trạm phục vụ từ **OSM** (`osmnx`), khoảng cách bằng **Dijkstra** và **A***, so sánh hai thuật toán (đặc tả mục 6.8) |
| **Bắt buộc (thực nghiệm)** | **Kiểm định bộ đánh giá** (tính lại cách làm thật, so với giờ giao thật); chọn phương pháp ghép chuyến và `H` trên validation (`β` giữ 0,15); so sánh các phương án ở mục 6.3 và 6.5 của đặc tả, gồm B có và không có `p_o`, dùng nhãn trễ thật thay cho `p_o`, có và không chia khu, Clarke–Wright so với GMM và K-means; độ nhạy theo quy tắc hạn giao, `v`, `t_dv`, `Q`, ngưỡng gộp điểm dừng, khoảng cách đường thật so với chim bay; kịch bản KB1–KB6 (KB6 so sánh giữa các khu). **KB4:** đường cong tỷ lệ trễ theo số shipper, đọc ra **số shipper cần thiết** `X` ở ba mức giờ làm, so với trung bình 11,9 người/ngày hiện nay trên tập test (đặc tả mục 7.2) |
| **Nếu kịp** | Lập lại vùng khi tải lệch quá `γ`; thời gian di chuyển theo giờ cao điểm trên bản đồ OSM |

**Bàn giao**
- Cho W2: các hàm `phan_vung(...)`, `chia_don(...)`, `du_bao(...)`, `tinh_gio_giao(...)` theo giao diện đã thống nhất.
- Cho W1: đồ thị OSM đã dựng và lộ trình của từng shipper dạng chuỗi nút đường phố, để mô phỏng trên web demo.
- Cho LT2, L1, L2: bảng kết quả, biểu đồ, kết quả từng kịch bản.

**Viết báo cáo:** 3.3 (hàm cốt lõi của A, B, dự báo và bộ đánh giá), 3.4 (chuẩn bị dữ liệu, hạn giao, ước lượng tham số).

**Quản lý chung:** tạo repo, duyệt code trước khi gộp, chủ trì họp hằng ngày.

### W1: Web demo bản đồ, định dạng tiểu luận
- Dựng giao diện Streamlit (bản đồ dùng folium hoặc pydeck) theo mục 4.2 của thầy:
  1. Bản đồ trạm với khu đề xuất và khu thật của GHN (`khu_goc` R01–R08), kèm tải và số shipper mỗi khu.
  2. Chọn một ngày, một đợt, một khu: xem điểm dừng cần giao (tô màu theo nguy cơ trễ), `k_w` chuyến của `k_w` shipper (mỗi shipper một màu), lộ trình đề xuất theo đường phố đặt cạnh lộ trình thật.
  3. **Mô phỏng di chuyển trên bản đồ OSM** (đặc tả mục 6.8, bước 6): mỗi shipper chạy theo lộ trình đường phố từ trạm qua các điểm dừng; vị trí nội suy theo `v` và `t_dv`; điểm dừng đổi màu khi giao xong, đỏ nếu quá hạn; có nút chạy, dừng, tua nhanh.
  4. Danh sách đơn bị dời sang đợt sau, kèm lý do.
  5. Trình diễn một biến động (shipper nghỉ) và một ngoại lệ, kèm trạng thái hệ thống trả về.
  6. *(Nếu kịp)* Bảng so sánh chỉ số giữa đề xuất và cách làm thật.
- Đến 04/01 làm trên dữ liệu mẫu có định dạng đầu ra như mục 5 của đặc tả. Từ 05/01 dùng kết quả thật qua hàm do W2 cung cấp.
- Viết **4.2** (trình diễn chương trình), kèm ảnh chụp màn hình.
- Từ 14/01: **định dạng toàn bộ tiểu luận** (mẫu trình bày, mục lục, đánh số hình và bảng, tài liệu tham khảo) và **phụ lục** (link repo, bảng ca kiểm thử, ảnh demo).

### W2: Khung chạy lại, tích hợp, kiểm thử
- Hiện thực **khung chạy lại theo đợt** (`src/replay.py`):
  - Vòng lặp từng ngày, từng đợt: lấy đơn thật đã về trạm, cộng đơn tồn, lấy shipper thật có mặt, gọi bài toán B cho từng khu, cập nhật đơn đã giao và đơn dời.
  - Lưu trạng thái: đơn tồn, số lần bị dời, tải thực tế từng khu.
  - Biến động: cho một tỷ lệ shipper nghỉ giữa ngày theo seed (KB3).
  - Tính chỉ số mỗi đợt và tổng hợp.
- Hiện thực **xử lý ngoại lệ** theo mục 6.6 của đặc tả (`THIEU_TOA_DO`, `NGOAI_KHU`, `THIEU_NANG_LUC`, `PHUONG_AN_DU_PHONG`) và **ghi nhật ký** vào `outputs/logs/`.
- Đến 04/01 dùng thuật toán giả (chia ngẫu nhiên) để khung chạy được trước; từ 05/01 dùng hàm thật của TN.
- `main.py`: điểm vào chạy toàn bộ, chọn phương án, trạm và kịch bản bằng tham số.
- Cung cấp cho W1 một hàm duy nhất trả kết quả một ngày, một đợt, một khu.
- Tổng hợp **bảng ca kiểm thử**: luồng thường, trường hợp biên, ngoại lệ. Ca cho phần thuật toán đã có trong `tests/`, bảng kết quả ở [Chuong3_3.5_Ca_kiem_thu_thuat_toan.md](Chuong3_3.5_Ca_kiem_thu_thuat_toan.md) (TN); W2 thêm ca cho `main.py`, ghi nhật ký và web demo.
- Viết **README**: cài đặt (gồm `osmnx`, `networkx`, `scikit-learn` cho K-means và GMM), chuẩn bị dữ liệu `vn_lastmile_tanbinh`, chạy đề xuất và đối chứng, chạy kiểm thử, mở demo.
- Viết **3.1, 3.2, 3.5**; **ghép Chương 3** (nhận 3.3, 3.4 từ TN).

### LT1: Lý thuyết phân vùng và đánh giá phản thực tế, hình pipeline
- **Cơ sở lý thuyết:**
  - Logistics chặng cuối và bài toán phân vùng giao hàng (districting): mục tiêu cân bằng tải, độ gọn, liền mạch.
  - Đánh giá chính sách mới trên dữ liệu lịch sử (chạy lại, kiểm định bộ đánh giá bằng cách làm thật).
  - Rò rỉ dữ liệu và chia dữ liệu theo thời gian.
- **2.1** Đặc tả bài toán A và B: bám mục 3 của [đặc tả](De_tai_Smart_Logistics.md).
- **2.2** Thiết kế dữ liệu, từ điển dữ liệu `vn_lastmile_tanbinh` (bám [Tu_dien_du_lieu.md](Tu_dien_du_lieu.md); tên trường, ý nghĩa, kiểu, đơn vị, cách xử lý khi thiếu; trường nào lấy thẳng, trường nào ước lượng, trường nào theo quy tắc). Dùng danh sách cột do TN gửi. Nêu rõ định nghĩa **điểm dừng** (đơn trùng toạ độ GPS) và **bản đồ OSM** là dữ liệu bổ sung.
- **2.4** Phương án đối chứng: khu thật và cách chia đơn thật của GHN (đối chứng 1, 2), giữ cách chia đơn thật nhưng xếp lại thứ tự giao (đối chứng 2b), chia xoay vòng, Clarke–Wright nguyên bản (không xét độ gấp), phân cụm trước bằng GMM hoặc K-means có trọng số, đối chứng theo AOI cho dự báo; những điều kiện giữ giống nhau khi so sánh.
- **4.1** Thiết kế kịch bản KB1–KB6: câu hỏi, dữ liệu, yếu tố thay đổi, chỉ số, điều kiện chấp nhận; KB4 trình bày theo hai cách đọc (cùng số shipper thì trễ giảm bao nhiêu; cùng mức trễ thì cần bao nhiêu shipper), ở ba mức giờ làm của shipper (đặc tả mục 7.2). TN chạy.
- **Kiểm tra điểm mới:** tìm các nghiên cứu về phân vùng và điều phối shipper chặng cuối ở Việt Nam, xác nhận điểm mới của đề tài (kết hợp dự báo trễ vào chia đơn, đánh giá trên dữ liệu thật của một trạm; đặc tả mục 9).
- **Hình:**
  - Pipeline tổng thể (vẽ theo sơ đồ chữ ở đặc tả mục 2.4, cùng mẫu hình với các hình khác).
  - Hai tầng quyết định: A theo tháng, B theo đợt.
  - Cách chia dữ liệu theo thời gian; thành phần nào dùng dữ liệu nào (đặc tả mục 4.2).

### LT2: Lý thuyết phân cụm, tối ưu và lộ trình
- **Cơ sở lý thuyết:**
  - K-means, k-means++ và K-means có trọng số (bài toán A).
  - Bài toán gán (MIP) và ràng buộc cân bằng tải (bài toán A).
  - Bài toán người du lịch (TSP); heuristic láng giềng gần nhất và 2-opt; OR-Tools.
  - **Bài toán định tuyến xe** (VRP) và các biến thể có sức chứa (CVRP), có khung thời gian (VRPTW); **thuật toán tiết kiệm Clarke–Wright** (phương pháp chính của bài toán B: công thức mức tiết kiệm, các bước ghép chuyến, ba ràng buộc `Q`, `H`, hạn giao, ví dụ tay với 4–5 điểm).
  - Cách tiếp cận "cluster-first, route-second" và **GMM** (phương án so sánh, viết ngắn): cụm hình elip so với cụm tròn của K-means. Chi tiết thuật toán EM để ở phụ lục.
  - Tổ hợp: công thức chia kẹo Euler (*stars and bars*) `C(K−1, Z−1)`; dùng để vét cạn cách chia shipper cho khu và để so sánh độ lớn không gian tìm kiếm của các bài toán (đặc tả mục 6.1).
  - **Bản đồ OSM** (OpenStreetMap, `osmnx`): mạng đường là đồ thị, nút là giao lộ, cạnh là đoạn đường. Đường đi ngắn nhất: **Dijkstra** và **A*** (heuristic chấp nhận được, vì sao A* cho cùng kết quả với Dijkstra, khi nào mỗi thuật toán nhanh hơn) (đặc tả mục 6.8).
  - Ghi chú: đường đi Euler (qua mọi cạnh) hợp với thu gom rác, quét đường; đề tài dùng "Euler" theo nghĩa công thức chia kẹo.
- **2.3** Lựa chọn và thiết kế phương pháp cho A và B: lý do chọn, cơ chế, tham số quan trọng (`Z`, `β`, `Q`, `H`, ngưỡng gộp điểm dừng, giới hạn thời gian giải).
- **4.3** Báo cáo kết quả định lượng: viết nhận xét từ bảng kết quả và biểu đồ TN bàn giao. TN duyệt số liệu.
- **Hình:**
  - Minh họa phân cụm có trọng số và gán cân bằng tải trên AOI.
  - Minh họa gộp điểm dừng, ghép chuyến Clarke–Wright (trước và sau khi ghép) rồi xếp lộ trình.
  - Minh họa Dijkstra và A* trên một đoạn bản đồ Tân Bình (số nút phải xét).

### LT3: Lý thuyết dự báo, chỉ số, mã giả
- **Cơ sở lý thuyết:**
  - Phân loại nhị phân mất cân bằng; Logistic Regression; boosting (LightGBM; đề tài không chạy CatBoost).
  - Hiệu chỉnh xác suất (Platt, Isotonic, biểu đồ độ tin cậy): viết ngắn, vì nhóm đã thử và không dùng (Brier không tốt hơn, đặc tả mục 6.4).
  - **K-fold theo thời gian** (rolling-origin, `TimeSeriesSplit`): so với K-fold thường, vì sao không được xáo trộn (rò rỉ dữ liệu tương lai).
  - Chỉ số dự báo (PR-AUC, Recall, Brier) và chỉ số vận hành (tỷ lệ trễ, tổng giờ trễ, hệ số biến thiên tải tính theo điểm dừng, tổng km, số shipper cần thiết, mức xáo trộn, sai số bộ đánh giá).
  - Cách dùng xác suất trễ làm trọng số ưu tiên (hàm phạt `P(s_o, p_o)`); vì sao không dùng đặc trưng của shipper.
- **2.5** Mã giả và logic xử lý: bám mục 6.7 của đặc tả (gộp điểm dừng, xếp ưu tiên, ghép chuyến Clarke–Wright, TSP) và khớp với code trong `src/`.
- **Hình:**
  - Lưu đồ xử lý một đợt của bài toán B, gồm nhánh dời đơn và ngoại lệ.
  - Minh họa biểu đồ độ tin cậy.
- Đối chiếu mục 1.5 (chỉ số) của L2 với phần lý thuyết chỉ số, để hai bên dùng cùng định nghĩa và công thức.

### L1 (Logistics): Nghiệp vụ trạm giao hàng, ghép báo cáo
- **1.1** Bối cảnh, phạm vi, đối tượng:
  - **Hiện trạng Việt Nam nói chung:** quy mô TMĐT, chi phí logistics so với GDP, chặng cuối là điểm nghẽn (nguồn: Bộ Công Thương, QĐ 2229/QĐ-TTg, Tạp chí Công Thương; xem slide 3).
  - **Trạm Tân Bình nói riêng:** mô hình giao hàng chặng cuối của GHN: trạm, 8 khu, AOI, shipper phụ trách khu; giao hàng theo đợt; số đơn, số shipper, tỷ lệ trễ (số liệu TN gửi).
  - Ranh giới quy trình: từ lúc trạm nhận hàng đến lúc giao cho khách. Nhóm đóng vai bộ phận điều phối của trạm.
  - Phân biệt rõ thông tin lấy từ dữ liệu, thông tin lấy từ tài liệu và quy tắc nhóm đặt (hạn giao).
- **1.2** Quy trình AS-IS đo từ dữ liệu (mỗi AOI có một shipper quen, các shipper quen giao 64% số đơn; ranh giới khu không chặt, mỗi shipper đi trung bình 3 trong 8 khu mỗi ngày) và vấn đề, có bằng chứng từ thống kê TN gửi; nêu rõ **giao nhiều đơn chưa chắc trễ** (tải tính theo điểm dừng và quãng đường). Kết thúc bằng **chi phí của hiện trạng** (đặc tả mục 2.3): chi phí trễ quy đổi, uy tín và mất khách, số shipper cần thiết. Thứ tự theo góp ý của thầy: hiện trạng → vấn đề → chi phí → chọn giải pháp.
- **1.4** Sơ đồ BPMN AS-IS và TO-BE: quản lý trạm, shipper, hệ thống điều phối; nhánh dời đơn và nhánh ngoại lệ.
- **Tổng quan tài liệu logistics:** giao hàng chặng cuối, phân vùng giao hàng, điều phối shipper, chi phí và tác động của giao trễ.
- **Ghép Chương 1, 2, 4 và Kết luận**; rà tính nhất quán giữa 4 chương.

### L2 (Logistics): Mục tiêu, hạn giao, kết quả
- **1.3** **Chọn giải pháp** (so sánh các phương án, lý do chọn phân vùng + điều phối + dự báo; slide 13), rồi cơ chế Smart Logistics: **Tối ưu hóa động** (trọng tâm), **Dự báo dựa trên AI** (đầu vào ưu tiên), **Tự động hóa** (ngoại lệ, lập lại phương án).
- **1.5** Mục tiêu (nghiệp vụ, chức năng, tiêu chí chấp nhận) và chỉ số (công thức, đơn vị, chiều cải thiện).
- **Căn cứ cho quy tắc hạn giao** (đặc tả mục 4.3): cam kết giao nhanh trong vài giờ của GHN hoặc các hãng tương tự cho quy tắc đã chốt "giao trong 4 giờ kể từ lúc nhận"; kèm nguồn tài liệu, đưa vào mục 1.5.
- **Nguồn cho phần chi phí** (đặc tả mục 2.3): chính sách miễn cước khi giao trễ của GHN, các khảo sát về giao trễ và mất khách; gửi L1 cho mục 1.2.
- **Đối chiếu tham số** TN ước lượng (tốc độ, thời gian giao mỗi điểm, số đơn mỗi shipper) với số liệu trong tài liệu, nêu chỗ khớp và chỗ lệch.
- **4.4** Phân tích kết quả và giới hạn, gồm kết luận về **số shipper cần thiết** theo KB4 (đặc tả mục 7.2); **Kết luận và hướng phát triển**.
- **Slide** tổng; mỗi người gửi slide phần mình.

---

## 3. Ma trận phân công theo khung của thầy

> **Chính:** người duy nhất chịu trách nhiệm viết và hoàn thành mục. **Cung cấp đầu vào:** gửi số liệu hoặc góp ý cho người chính, không cùng viết.

| Mục | Chính | Cung cấp đầu vào |
|---|---|---|
| 1.1 Bối cảnh, phạm vi, đối tượng | L1 | L2 |
| 1.2 Quy trình AS-IS, vấn đề và chi phí | L1 | TN (thống kê), L2 (nguồn chi phí) |
| 1.3 Chọn giải pháp và cơ chế Smart Logistics | L2 | LT1 |
| 1.4 Sơ đồ AS-IS, TO-BE | L1 | W2 |
| 1.5 Mục tiêu, chỉ số, tiêu chí chấp nhận | L2 | LT3 |
| Cơ sở lý thuyết: phân vùng, đánh giá phản thực tế | LT1 | |
| Cơ sở lý thuyết: phân cụm, tối ưu, lộ trình | LT2 | |
| Cơ sở lý thuyết: dự báo, hiệu chỉnh, chỉ số | LT3 | |
| 2.1 Đặc tả bài toán | LT1 | L1 |
| 2.2 Thiết kế dữ liệu | LT1 | TN (danh sách cột, quy tắc làm sạch, tham số ước lượng), L2 (quy tắc hạn giao) |
| 2.3 Phương pháp xử lý | LT2 | TN (cấu hình thực tế) |
| 2.4 Phương án đối chứng | LT1 | TN |
| 2.5 Mã giả | LT3 | W2 |
| 3.1 Công nghệ, môi trường | W2 | |
| 3.2 Cấu trúc chương trình | W2 | TN |
| 3.3 Hàm cốt lõi | TN | W2 (khung chạy lại, ngoại lệ) |
| 3.4 Chuẩn bị dữ liệu | TN | |
| 3.5 Kiểm thử, README | W2 | TN (ca kiểm thử phần thuật toán) |
| 4.1 Kịch bản đánh giá | LT1 | L2 |
| 4.2 Trình diễn (web demo, mô phỏng OSM) | W1 | W2, TN (đồ thị OSM, lộ trình) |
| 4.3 Kết quả định lượng | LT2 | TN (bảng, biểu đồ) |
| 4.4 Phân tích kết quả, giới hạn | L2 | L1, TN |
| Kết luận, hướng phát triển | L2 | L1 |
| Hình pipeline, hai tầng quyết định, chia dữ liệu | LT1 | |
| Hình gán cân bằng tải, ghép chuyến Clarke–Wright, lộ trình, Dijkstra/A* | LT2 | |
| Hình lưu đồ một đợt, độ tin cậy | LT3 | |
| Sơ đồ BPMN | L1 | |
| Ghép Chương 1, 2, 4, Kết luận | L1 | |
| Ghép Chương 3 | W2 | |
| Định dạng tiểu luận, tài liệu tham khảo, phụ lục | W1 | Mỗi người gửi tài liệu mình trích dẫn |
| Slide | L2 | Mỗi người làm slide phần mình |

---

## 4. Số trang tiểu luận

Thầy không quy định số trang. Nhóm chốt **40–80 trang, mục tiêu khoảng 70 trang**, tính từ bìa đến hết tài liệu tham khảo, **không tính phụ lục**. Số trang tính theo định dạng của file Chương 1 hiện tại (A4, Times New Roman, giãn dòng 1,5, lề trái 3 cm, các lề khác 2 cm) và **tính cả hình, bảng**. Không giảm cỡ chữ, giãn dòng hay lề để vừa số trang.

> **Gọn / Mục tiêu / Tối đa:** mức viết ngắn nhất vẫn đủ ý, mức nên nhắm tới và mức không được vượt. **Nháp 02/01:** số trang ước tính của bản nháp ngày 02/01/2027, tính theo số trang Word ghi trong file hoặc theo số chữ (Ndung Chương 1.docx, LT1 PDF, LT2-2.3.docx, LT3_2.5 bản gọn, Chuong3_3.3, 3.4 và 3.5). Người ghép cập nhật cột này khi ghép.

| Mục | Người viết | Gọn | Mục tiêu | Tối đa | Nháp 02/01 | Giữ gì, cắt gì |
|---|---|---|---|---|---|---|
| Phần đầu: bìa, lời cảm ơn, nhận xét giảng viên, phân công và mức đóng góp, mục lục, danh mục hình, bảng, từ viết tắt | W1 | 5 | 6 | 6 | | |
| **Chương 1** | | **8** | **13** | **14** | **≈27** | Cần cắt khoảng một nửa |
| 1.1 Bối cảnh, phạm vi, đối tượng | L1 | 1,5 | 2,5 | 2,5 | ≈4,5 | Hiện trạng Việt Nam tối đa nửa trang; còn lại là trạm Tân Bình, ranh giới quy trình, thực thể, các bên, điều kiện vận hành |
| 1.2 Quy trình AS-IS, vấn đề và chi phí | L1 | 2,5 | 3,5 | 4 | ≈6 | Mỗi vấn đề một bằng chứng số liệu; chi phí của hiện trạng gọn trong 1 trang |
| 1.3 Chọn giải pháp và cơ chế Smart Logistics | L2 | 1 | 2 | 2 | ≈4 | Bảng so sánh phương án và bảng trụ cột; bỏ lý thuyết chung về Smart Logistics |
| 1.4 Sơ đồ AS-IS, TO-BE | L1 | 2 | 3 | 3,5 | ≈8 | Mỗi sơ đồ 1 trang, kèm vài dòng đọc sơ đồ; bảng mô tả từng bước chuyển ra phụ lục |
| 1.5 Mục tiêu, chỉ số, tiêu chí chấp nhận | L2 | 1 | 2 | 2 | ≈4,5 | Một bảng chỉ số (ý nghĩa, công thức, đơn vị, chiều cải thiện); công thức chỉ đặt ở đây |
| **Chương 2** | | **13** | **23** | **26** | **≈33** | Cần cắt khoảng 10 trang |
| 2.1 Đặc tả bài toán | LT1 | 1,5 | 2,5 | 3 | ≈3,5 | Bảng đặc tả 7 thành phần cho A, dự báo, B; hình pipeline tính vào mục đặt hình |
| 2.2 Thiết kế dữ liệu | LT1 | 1,5 | 2,5 | 3 | ≈3,5 | Thân bài giữ các trường chi phối logic, hạn giao, cấu trúc đầu vào và đầu ra; từ điển dữ liệu đầy đủ chuyển ra phụ lục |
| 2.3 Lý thuyết phân cụm, tối ưu, lộ trình | LT2 | 2 | 3,5 | 3,5 | ≈6 | Chỉ phương pháp có chạy; VRP và Clarke–Wright kèm ví dụ tay giữ ở thân bài vì là phương pháp chính; GMM chỉ một đoạn ngắn, chi tiết thuật toán EM chuyển ra phụ lục |
| 2.3 Lý thuyết dự báo, hiệu chỉnh, chỉ số | LT3 | 2 | 3 | 3,5 | ≈6,5 | Chỉ giải thích vì sao chọn chỉ số, không lặp bảng công thức của 1.5 |
| 2.3 Thiết kế phương pháp A, B, dự báo (tham số, kiểm tra, ngoại lệ) | LT2 | 3 | 5,5 | 6 | ≈6 | |
| 2.4 Phương án đối chứng | LT1 | 1 | 2 | 2,5 | ≈2 | |
| 2.5 Mã giả | LT3 | 2 | 4 | 4,5 | ≈6 | Giữ luồng chính, A, B, dự báo và ca nhỏ kiểm tra logic; bảng truy vết có thể chuyển ra phụ lục |
| **Chương 3** | | **8** | **13,5** | **15** | ≈10 (chưa có 3.1, 3.2) | |
| 3.1 Công nghệ, môi trường | W2 | 0,5 | 1 | 1 | | Một bảng thư viện và vai trò |
| 3.2 Cấu trúc chương trình | W2 | 1 | 1,5 | 2 | | Bảng trách nhiệm, sơ đồ mô-đun `src/`, điểm vào `main.py` |
| 3.3 Hàm cốt lõi | TN | 3 | 5,5 | 6 | ≈4,7 | Chỉ trích đoạn code quyết định kết quả; code dài chuyển ra phụ lục |
| 3.4 Chuẩn bị dữ liệu | TN | 2 | 3,5 | 4 | ≈3,8 | |
| 3.5 Kiểm thử, README | W2 | 1,5 | 2 | 2 | ≈1,6 (phần TN) | Bảng 8–12 ca tiêu biểu (TN đã viết 11 ca thuật toán); bảng ca thử đầy đủ chuyển ra phụ lục |
| **Chương 4** | | **7** | **13,5** | **15** | | |
| 4.1 Kịch bản đánh giá | LT1 | 1 | 2 | 2,5 | | Một bảng KB1–KB6 |
| 4.2 Trình diễn | W1 | 1,5 | 2,5 | 3 | | Ảnh một lần xử lý từ đầu đến cuối và một ngoại lệ |
| 4.3 Kết quả định lượng | LT2 | 3 | 6 | 6,5 | | Mục dài nhất Chương 4: mỗi kịch bản một bảng đối chứng, giải pháp, chênh lệch; bảng độ nhạy chi tiết chuyển ra phụ lục |
| 4.4 Phân tích kết quả, giới hạn | L2 | 1,5 | 3 | 3 | | Trả lời 6 câu hỏi ở mục 4.4 của thầy; số shipper cần thiết |
| Kết luận, hướng phát triển | L2 | 1 | 1,5 | 2 | | |
| Tài liệu tham khảo | W1 | 1 | 2 | 2 | | |
| **Tổng** | | **43** | **72,5** | **80** | | |

**Quy tắc:**
- **Mỗi mục không vượt cột Tối đa.** Người ghép (L1 cho Chương 1, 2, 4; W2 cho Chương 3) báo lại mục vượt, người viết tự cắt.
- **Chương 1 và Chương 2 đang vượt mức tối đa.** Cắt theo cột "Giữ gì, cắt gì" trước hạn ghép bài 15/01.
- **Thứ tự chuyển ra phụ lục khi dư trang:** từ điển dữ liệu đầy đủ, bảng ca thử đầy đủ, code dài, bảng độ nhạy chi tiết, bảng mô tả từng bước BPMN, lý thuyết mở rộng. Lý thuyết chung không gắn với phương pháp đang chạy thì cắt hẳn.
- **Khi thiếu trang:** bổ sung vào 4.3 và 4.4 (thêm kết quả, phân tích), không thêm lý thuyết vào Chương 1 hay 2.3.
- **Không viết một nội dung ở hai nơi:** công thức chỉ số đặt ở 1.5; thông tin dữ liệu đặt ở 2.2, còn 3.4 chỉ ghi cách chuẩn bị.

---

## 5. Chuỗi bàn giao

Người trước làm xong thì bàn giao. Người sau xác nhận "đã nhận" trong ngày.

| Bước | Người giao | Bàn giao gì | Cho ai | Hạn |
|---|---|---|---|---|
| 1 | TN | Repo, cấu trúc thư mục, quy định chung | Cả nhóm | 15/12 |
| 2 | TN | Dữ liệu mẫu: vài ngày đơn của một trạm, có tọa độ, có vài ca lỗi | W1, W2 | 16/12 |
| 3 | TN, W2 | Thống nhất giao diện các hàm `phan_vung`, `chia_don`, `du_bao`, `tinh_gio_giao` và định dạng đầu ra | Cả tổ IT | 17/12 |
| 4 | L2 | Quy tắc hạn giao có nguồn | TN, LT1 | 17/12 |
| 5 | TN | Dữ liệu sạch, nhãn trễ và thống kê hiện trạng | L1 | 17/12 |
| 6 | TN | Danh sách cột dữ liệu sạch, tham số ước lượng | LT1, L2 | 21/12 |
| 7 | TN | Thuật toán và mô hình đã chạy thật, cấu hình (`Z`, `H`, mô hình dự báo được chọn), sai số bộ đánh giá (cấu hình sơ bộ; phương pháp chính của B và tham số chốt trên validation 02/01) | LT2, LT3 | 31/12 |
| 8 | W2 | Khung chạy lại với thuật toán giả | W1, LT3 | 30/12 |
| 9 | TN | Hàm thật của A, B, dự báo và bộ đánh giá | W2 | 04/01 |
| 9b | TN | Đồ thị OSM Tân Bình, ma trận khoảng cách, lộ trình từng shipper theo nút đường phố | W1, W2 | 07/01 |
| 10 | TN | Bảng kết quả, biểu đồ, kết quả các kịch bản (sơ bộ 11/01, đầy đủ 12/01) | LT2, L1, L2 | 12/01 |
| 11 | W2 | Hệ thống tích hợp hoàn chỉnh, README | Cả nhóm | 07/01 |
| 12 | Cả nhóm | Phần viết của mình: gửi người ghép trước hạn nộp chương (Chương 1: 18/12, Chương 2: 31/12, Chương 3: 07/01, Chương 4: 14/01) | L1 (Chương 1, 2, 4), W2 (Chương 3) | theo chương |
| 13 | L1 | Bản ghép toàn bài | W1 (định dạng) | 15/01 |

**Cách bàn giao:** đẩy lên repo hoặc thư mục Drive chung, nhắn vào nhóm chat: đã xong gì, nằm ở đâu, lưu ý gì.

---

## 6. Kế hoạch theo ngày

Xem [Deadline.md](Deadline.md): kế hoạch 4 tuần theo từng ngày, các mốc bắt buộc và hạn chót của từng người.

---

## 7. Minh chứng nộp trên Courses

| Hạng mục | Người chịu trách nhiệm |
|---|---|
| Tiểu luận | L1 (ghép Chương 1, 2, 4), W2 (ghép Chương 3), W1 (định dạng, phụ lục) |
| Slide | L2 |
| Mã nguồn | W2 (khung chạy lại, tích hợp), TN (dữ liệu, thuật toán, mô hình, bộ đánh giá) |
| Dữ liệu | TN (mô tả nguồn `vn_lastmile_tanbinh`, script làm sạch, cấu hình tham số, seed, cách tải bản đồ OSM) |
| Kiểm thử | W2 |
| Thực nghiệm | TN (cấu hình, kết quả chạy), LT1 (kịch bản), LT2 (bảng kết quả trong báo cáo) |
| Web demo | W1 |

---

## 8. Quy tắc làm việc nhóm

- **Mỗi việc chỉ có 1 người chịu trách nhiệm**; người cung cấp đầu vào không cùng viết.
- **Chỉ TN làm sạch, sửa dữ liệu và chạy thực nghiệm.** Ai cần số liệu thì nhắn TN, không tự chạy riêng.
- **Không đưa dữ liệu lên repo** (tải từ Hugging Face):
  - TN gửi riêng cho W1, W2 các file trong `data/processed/` (`don.parquet`, `tham_so.json`, `shipper_ngay.csv`, `tram.csv`, `khu_de_xuat.csv`, `phan_vung.json`, `nguy_co_tre.parquet`, `tham_so_B.json`, `lo_trinh_mau.json`, `lo_trinh_mau_duong.geojson`) qua thư mục Drive chỉ chia sẻ cho đúng người cần hoặc tin nhắn riêng; không đăng nhóm chung, không để link công khai.
  - Đặt file đúng đường dẫn `data/processed/` (đã nằm trong `.gitignore`). Không dùng `git add -f`, không chụp bảng dữ liệu vào PR hoặc issue.
  - Web demo đọc dữ liệu thật chỉ chạy trên máy, không deploy lên mạng công khai.
  - Test trong repo không được đòi file dữ liệu thật: dùng vài dòng dữ liệu tự tạo trong file test (chỉ để kiểm tra code), hoặc bỏ qua bằng `pytest.mark.skipif` khi không có `data/processed/`. Thực nghiệm luôn chạy trên dữ liệu thật.
- **Phân biệt rõ ba loại thông tin:** lấy thẳng từ dữ liệu, ước lượng từ dữ liệu, quy tắc nhóm đặt (chỉ có hạn giao). Mọi bảng, hình, đoạn viết phải ghi rõ loại.
- **Lý thuyết bám cấu hình thật:** LT1–LT3 chỉ viết chi tiết những phương pháp TN xác nhận có chạy (xác nhận 30/12–31/12).
- **Hình vẽ thống nhất:** cùng công cụ (draw.io), cùng bảng màu, cùng tên gọi (Bài toán A, Bài toán B, dự báo, `p_o`, trạm, khu, AOI, đợt, điểm dừng). LT1 dựng mẫu trước 29/12.
- **Họp nhanh hằng ngày** 15 phút, online, TN chủ trì: đã làm gì, sẽ làm gì, đang vướng gì.
- **Báo cáo viết chung** trên Google Docs theo mục lục 4 chương từ 15/12; mỗi mục ghi tên người phụ trách.
- **Code:** mỗi người làm trên nhánh riêng; TN duyệt trước khi gộp.
- **Mỗi tuần 1 chương: nộp thứ Sáu** (18/12, 01/01, 08/01, 15/01), **thứ Bảy, Chủ nhật sửa, thứ Hai báo cáo thầy** (21/12, 04/01, 11/01, 18/01). Lịch từng ngày: [Deadline.md](Deadline.md), [Theo_doi_deadline.xlsx](Theo_doi_deadline.xlsx).
- **Trễ hạn:** báo ngay cho TN trong ngày.
- **Thuyết trình:** mỗi người trình bày phần mình phụ trách.
