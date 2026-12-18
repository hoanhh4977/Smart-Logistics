# Phân công nhóm (4 tuần: 15/12/2026 – 11/01/2027)

**Đề tài:** Phân vùng và điều phối shipper chặng cuối kết hợp dự báo nguy cơ giao trễ trong thương mại điện tử (dữ liệu thật LaDe của Cainiao)

**Nhóm:** 8 thành viên, chia 4 tổ:

| Tổ | Số người | Mã | Việc chính |
|---|---|---|---|
| Dữ liệu và thực nghiệm | 1 (IT) | **TN** (nhóm trưởng) | Dữ liệu, thuật toán bài toán A và B, mô hình dự báo, chạy toàn bộ thực nghiệm |
| Hệ thống và demo | 2 (IT) | **W1**, **W2** | Khung chạy lại theo đợt, xử lý ngoại lệ, web demo bản đồ, kiểm thử, README |
| Cơ sở lý thuyết và hình minh họa | 3 (IT) | **LT1**, **LT2**, **LT3** | Lý thuyết phương pháp, đặc tả, mã giả, hình minh họa |
| Logistics | 2 (Logistics) | **L1**, **L2** | Nghiệp vụ trạm giao hàng, quy tắc hạn giao, phân tích kết quả, ghép báo cáo, slide |

**Tài liệu liên quan:**
- Khung báo cáo của thầy: [Yeu_cau_cua_thay.md](Yeu_cau_cua_thay.md)
- Đặc tả bài toán: [De_tai_LaDe_Logistics.md](De_tai_LaDe_Logistics.md)
- Sơ đồ tổng quan: [So_do_pipeline_tong_quan.png](So_do_pipeline_tong_quan.png)
- Lịch và hạn chót: [Deadline.md](Deadline.md)
- Dữ liệu: https://huggingface.co/datasets/Cainiao-AI/LaDe (phần giao hàng LaDe-D)

**Ba thành phần của đề tài** (chi tiết ở đặc tả):

| Thành phần | Làm gì | Tần suất |
|---|---|---|
| **Bài toán A** | Chia vùng phục vụ của trạm thành các khu cân bằng tải, phân số shipper cho từng khu | Theo tháng |
| **Dự báo** | Mô hình học máy cho xác suất trễ `p_o` của mỗi đơn khi trạm nhận đơn | Mỗi đơn |
| **Bài toán B** | Trong mỗi khu, chia đơn cho shipper, ưu tiên đơn gấp và đơn nguy cơ cao, xếp thứ tự giao | Mỗi đợt giao |

**Nguyên tắc dữ liệu:** dùng toàn bộ dữ liệu thật, **không sinh dữ liệu giả**. Tham số vận hành được ước lượng từ dữ liệu. Phần duy nhất không có sẵn trong dữ liệu là **quy tắc hạn giao** (đặc tả mục 4.3).

---

## 1. Vai trò

| Mã | Họ tên | Ngành | Vai trò | Mục báo cáo chính |
|---|---|---|---|---|
| **TN** | Nguyễn Hoàng Anh | IT | **Nhóm trưởng.** Dữ liệu, thuật toán A và B, mô hình dự báo, bộ đánh giá, toàn bộ thực nghiệm; quản lý repo | 3.3, 3.4 |
| **W1** | Nguyễn Quách Nguyên Khang | IT | Web demo bản đồ (Streamlit); định dạng tiểu luận, phụ lục | 4.2 |
| **W2** | Nguyễn Quang Trung Kiên | IT | Khung chạy lại theo đợt, xử lý ngoại lệ, ghi nhật ký, `main.py`; kiểm thử; README; ghép Chương 3 | 3.1, 3.2, 3.5 |
| **LT1** | Huỳnh Nguyễn Mỹ Huyền | IT | Lý thuyết bài toán phân vùng và đánh giá phản thực tế; đặc tả, thiết kế dữ liệu, đối chứng, kịch bản; hình pipeline | 2.1, 2.2, 2.4, 4.1 |
| **LT2** | Đỗ Hữu Huân | IT | Lý thuyết phân cụm, bài toán gán có ràng buộc, TSP và OR-Tools; phương pháp xử lý; viết kết quả định lượng | 2.3, 4.3 |
| **LT3** | Đinh Hồ Thống Nhất | IT | Lý thuyết dự báo và hiệu chỉnh xác suất; chỉ số đánh giá; mã giả; hình luồng xử lý | 2.5 |
| **L1** | Châu Trung Hiếu | Logistics | Nghiệp vụ trạm giao hàng (trạm, AOI, shipper), quy trình AS-IS, sơ đồ AS-IS và TO-BE; tổng quan tài liệu; **ghép báo cáo** | 1.1, 1.2, 1.4 |
| **L2** | Huỳnh Phạm Thảo Ngọc | Logistics | Mục tiêu, chỉ số; **căn cứ cho quy tắc hạn giao**; đối chiếu tham số ước lượng với tài liệu; phân tích kết quả; kết luận; slide | 1.3, 1.5, 4.4, Kết luận |

> Email và thông tin liên hệ: xem mục 12 của [đặc tả](De_tai_LaDe_Logistics.md).

---

## 2. Công việc từng người

### TN (nhóm trưởng): Dữ liệu, thuật toán và thực nghiệm

**Dữ liệu** (đặc tả mục 4)
- Tải LaDe-D của Thượng Hải và Hàng Châu từ Hugging Face; chuẩn hóa tên cột; làm sạch.
- Kiểm tra giả thuyết "mỗi `region_id` là một trạm"; chọn trạm chính ở Thượng Hải (đã chốt 18/12, theo số đơn trên tập train: 42, 87, 71, 8, 45).
- Quy tắc hạn giao đã chốt 17/12: giao trong 3 giờ kể từ lúc nhận (đặc tả mục 4.3); gắn nhãn trễ.
- Ước lượng từ dữ liệu: vị trí trạm, số shipper mỗi ngày, các đợt giao, `v`, `t_dv`, `Q` (đặc tả mục 4.4).
- Thống kê hiện trạng gửi L1: số đơn mỗi ngày, tỷ lệ trễ theo trạm, AOI, giờ nhận; tải từng shipper; quan hệ giữa tải và trễ.
- Chia train (01/06–31/08), validation (tháng 9), test (tháng 10); bỏ tháng 5 vì gần như không có đơn.

**Thuật toán và mô hình**

| Mức | Nội dung |
|---|---|
| **Bắt buộc** | **A:** K-means có trọng số + gán cân bằng tải (MIP) + phân bổ shipper; đối chứng là khu thật của Cainiao. **Dự báo:** đối chứng theo AOI, Logistic Regression, LightGBM hoặc CatBoost, hiệu chỉnh xác suất. **B:** chọn đơn theo ưu tiên, phân cụm có sức chứa, xếp thứ tự giao bằng OR-Tools; đối chứng là cách chia đơn thật, chia xoay vòng và thuật toán tiết kiệm Clarke–Wright |
| **Bắt buộc (thực nghiệm)** | **Kiểm định bộ đánh giá** (tính lại cách làm thật, so với giờ giao thật); chọn `Z`, `β`, `λ` trên validation; so sánh các phương án ở mục 6.3 và 6.5 của đặc tả, gồm B có và không có `p_o`, và mức trần; độ nhạy theo quy tắc hạn giao và `v`, `t_dv`, `Q`; kịch bản KB1–KB6 |
| **Nếu kịp** | Quãng đường theo mạng đường của LaDe; ghép đơn lấy hàng từ LaDe-P; lập lại vùng khi tải lệch quá `γ` |

**Bàn giao**
- Cho W2: các hàm `phan_vung(...)`, `chia_don(...)`, `du_bao(...)`, `tinh_gio_giao(...)` theo giao diện đã thống nhất.
- Cho LT2, L1, L2: bảng kết quả, biểu đồ, kết quả từng kịch bản.

**Viết báo cáo:** 3.3 (hàm cốt lõi của A, B, dự báo và bộ đánh giá), 3.4 (chuẩn bị dữ liệu, hạn giao, ước lượng tham số).

**Quản lý chung:** tạo repo, duyệt code trước khi gộp, chủ trì họp hằng ngày.

### W1: Web demo bản đồ, định dạng tiểu luận
- Dựng giao diện Streamlit (bản đồ dùng folium hoặc pydeck) theo mục 4.2 của thầy:
  1. Bản đồ trạm với khu đề xuất và khu thật của Cainiao, kèm tải và số shipper mỗi khu.
  2. Chọn một ngày, một đợt, một khu: xem đơn cần giao (tô màu theo nguy cơ trễ), đơn được chia cho từng shipper, lộ trình đề xuất đặt cạnh lộ trình thật.
  3. Danh sách đơn bị dời sang đợt sau, kèm lý do.
  4. Trình diễn một biến động (shipper nghỉ) và một ngoại lệ, kèm trạng thái hệ thống trả về.
  5. *(Nếu kịp)* Bảng so sánh chỉ số giữa đề xuất và cách làm thật.
- Đến 28/12 làm trên dữ liệu mẫu có định dạng đầu ra như mục 5 của đặc tả. Từ 29/12 chuyển sang kết quả thật qua hàm do W2 cung cấp.
- Viết **4.2** (trình diễn chương trình), kèm ảnh chụp màn hình.
- Từ 07/01: **định dạng toàn bộ tiểu luận** (mẫu trình bày, mục lục, đánh số hình và bảng, tài liệu tham khảo) và **phụ lục** (link repo, bảng ca kiểm thử, ảnh demo).

### W2: Khung chạy lại, tích hợp, kiểm thử
- Hiện thực **khung chạy lại theo đợt** (`src/replay.py`):
  - Vòng lặp từng ngày, từng đợt: lấy đơn thật đã về trạm, cộng đơn tồn, lấy shipper thật có mặt, gọi bài toán B cho từng khu, cập nhật đơn đã giao và đơn dời.
  - Lưu trạng thái: đơn tồn, số lần bị dời, tải thực tế từng khu.
  - Biến động: cho một tỷ lệ shipper nghỉ giữa ngày theo seed (KB3).
  - Tính chỉ số mỗi đợt và tổng hợp.
- Hiện thực **xử lý ngoại lệ** theo mục 6.6 của đặc tả (`THIEU_TOA_DO`, `NGOAI_KHU`, `THIEU_NANG_LUC`, `PHUONG_AN_DU_PHONG`) và **ghi nhật ký** vào `outputs/logs/`.
- Đến 28/12 dùng thuật toán giả (chia ngẫu nhiên) để khung chạy được trước; từ 29/12 thay bằng hàm thật của TN.
- `main.py`: điểm vào chạy toàn bộ, chọn phương án, trạm và kịch bản bằng tham số.
- Cung cấp cho W1 một hàm duy nhất trả kết quả một ngày, một đợt, một khu.
- Tổng hợp **bảng ca kiểm thử**: luồng thường, trường hợp biên, ngoại lệ. TN gửi ít nhất 3 ca cho phần thuật toán.
- Viết **README**: cài đặt, tải và chuẩn bị dữ liệu LaDe, chạy đề xuất và đối chứng, chạy kiểm thử, mở demo.
- Viết **3.1, 3.2, 3.5**; **ghép Chương 3** (nhận 3.3, 3.4 từ TN).

### LT1: Lý thuyết phân vùng và đánh giá phản thực tế, hình pipeline
- **Cơ sở lý thuyết:**
  - Logistics chặng cuối và bài toán phân vùng giao hàng (districting): mục tiêu cân bằng tải, độ gọn, liền mạch.
  - Đánh giá chính sách mới trên dữ liệu lịch sử (chạy lại, kiểm định bộ đánh giá bằng cách làm thật).
  - Rò rỉ dữ liệu và chia dữ liệu theo thời gian.
- **2.1** Đặc tả bài toán A và B: bám mục 3 của [đặc tả](De_tai_LaDe_Logistics.md).
- **2.2** Thiết kế dữ liệu, từ điển dữ liệu LaDe-D (tên trường, ý nghĩa, kiểu, đơn vị, cách xử lý khi thiếu; trường nào lấy thẳng, trường nào ước lượng, trường nào theo quy tắc). Dùng danh sách cột do TN gửi.
- **2.4** Phương án đối chứng: khu thật và cách chia đơn thật của Cainiao, chia xoay vòng, thuật toán tiết kiệm Clarke–Wright, đối chứng theo AOI cho dự báo; những điều kiện giữ giống nhau khi so sánh.
- **4.1** Thiết kế kịch bản KB1–KB6: câu hỏi, dữ liệu, yếu tố thay đổi, chỉ số, điều kiện chấp nhận. TN chạy.
- **Kiểm tra điểm mới:** tìm các bài báo đã dùng LaDe, xác nhận chưa ai làm phân vùng và chia đơn có xét trễ trên LaDe (đặc tả mục 9).
- **Hình:**
  - Pipeline tổng thể (chỉnh từ [So_do_pipeline_tong_quan.png](So_do_pipeline_tong_quan.png) cho thống nhất mẫu hình).
  - Hai tầng quyết định: A theo tháng, B theo đợt.
  - Cách chia dữ liệu theo thời gian; thành phần nào dùng dữ liệu nào (đặc tả mục 4.2).

### LT2: Lý thuyết phân cụm, tối ưu và lộ trình
- **Cơ sở lý thuyết:**
  - K-means, k-means++ và K-means có trọng số.
  - Phân cụm có ràng buộc sức chứa; bài toán gán (MIP) và ràng buộc cân bằng tải.
  - Bài toán người du lịch (TSP); heuristic láng giềng gần nhất và 2-opt; OR-Tools; cách tiếp cận "cluster-first, route-second".
  - Bài toán định tuyến xe (VRP) và các biến thể có sức chứa (CVRP), có khung thời gian (VRPTW); thuật toán tiết kiệm Clarke–Wright (công thức mức tiết kiệm, các bước ghép chuyến, ví dụ tay với 4–5 điểm).
- **2.3** Lựa chọn và thiết kế phương pháp cho A và B: lý do chọn, cơ chế, tham số quan trọng (`Z`, `β`, `λ`, giới hạn thời gian giải).
- **4.3** Báo cáo kết quả định lượng: viết nhận xét từ bảng kết quả và biểu đồ TN bàn giao. TN duyệt số liệu.
- **Hình:**
  - Minh họa phân cụm có trọng số và gán cân bằng tải trên AOI.
  - Minh họa phân cụm có sức chứa rồi xếp lộ trình.

### LT3: Lý thuyết dự báo, chỉ số, mã giả
- **Cơ sở lý thuyết:**
  - Phân loại nhị phân mất cân bằng; Logistic Regression; boosting (LightGBM hoặc CatBoost, chỉ mô hình TN xác nhận có chạy).
  - Hiệu chỉnh xác suất (Platt, Isotonic, biểu đồ độ tin cậy).
  - Chỉ số dự báo (PR-AUC, Recall, Brier) và chỉ số vận hành (tỷ lệ trễ, tổng giờ trễ, hệ số biến thiên tải, mức xáo trộn, sai số bộ đánh giá).
  - Cách dùng xác suất trễ làm trọng số ưu tiên (hàm phạt `P(s_o, p_o)`); vì sao không dùng đặc trưng của shipper.
- **2.5** Mã giả và logic xử lý: bám mục 6.7 của đặc tả và khớp với code của W2.
- **Hình:**
  - Lưu đồ xử lý một đợt của bài toán B, gồm nhánh dời đơn và ngoại lệ.
  - Minh họa biểu đồ độ tin cậy.
- Đối chiếu mục 1.5 (chỉ số) của L2 với phần lý thuyết chỉ số, để hai bên dùng cùng định nghĩa và công thức.

### L1 (Logistics): Nghiệp vụ trạm giao hàng, ghép báo cáo
- **1.1** Bối cảnh, phạm vi, đối tượng:
  - Mô hình giao hàng chặng cuối của Cainiao: trạm, vùng phục vụ, AOI, shipper phụ trách AOI; giao hàng theo đợt.
  - Ranh giới quy trình: từ lúc trạm nhận hàng đến lúc giao cho khách. Nhóm đóng vai bộ phận điều phối của trạm.
  - Phân biệt rõ thông tin lấy từ dữ liệu, thông tin lấy từ tài liệu và quy tắc nhóm đặt (hạn giao).
- **1.2** Quy trình AS-IS đo từ dữ liệu (khu giao cố định theo AOI, đơn theo AOI về shipper của AOI) và vấn đề, có bằng chứng từ thống kê TN gửi.
- **1.4** Sơ đồ BPMN AS-IS và TO-BE: quản lý trạm, shipper, hệ thống điều phối; nhánh dời đơn và nhánh ngoại lệ.
- **Tổng quan tài liệu logistics:** giao hàng chặng cuối, phân vùng giao hàng, điều phối shipper, chi phí và tác động của giao trễ.
- **Ghép Chương 1, 2, 4 và Kết luận**; rà tính nhất quán giữa 4 chương.

### L2 (Logistics): Mục tiêu, hạn giao, kết quả
- **1.3** Cơ chế Smart Logistics: **Tối ưu hóa động** (trọng tâm), **Dự báo dựa trên AI** (đầu vào ưu tiên), **Tự động hóa** (ngoại lệ, lập lại phương án).
- **1.5** Mục tiêu (nghiệp vụ, chức năng, tiêu chí chấp nhận) và chỉ số (công thức, đơn vị, chiều cải thiện).
- **Căn cứ cho quy tắc hạn giao** (đặc tả mục 4.3): cam kết giao nhanh trong vài giờ của Cainiao hoặc các hãng tương tự cho quy tắc đã chốt "giao trong 3 giờ kể từ lúc nhận"; kèm nguồn tài liệu, đưa vào mục 1.5.
- **Đối chiếu tham số** TN ước lượng (tốc độ, thời gian giao mỗi điểm, số đơn mỗi shipper) với số liệu trong tài liệu, nêu chỗ khớp và chỗ lệch.
- **4.4** Phân tích kết quả và giới hạn; **Kết luận và hướng phát triển**.
- **Slide** tổng; mỗi người gửi slide phần mình.

---

## 3. Ma trận phân công theo khung của thầy

> **Chính:** người duy nhất chịu trách nhiệm viết và hoàn thành mục. **Cung cấp đầu vào:** gửi số liệu hoặc góp ý cho người chính, không cùng viết.

| Mục | Chính | Cung cấp đầu vào |
|---|---|---|
| 1.1 Bối cảnh, phạm vi, đối tượng | L1 | L2 |
| 1.2 Quy trình AS-IS và vấn đề | L1 | TN (thống kê) |
| 1.3 Giải pháp và cơ chế Smart Logistics | L2 | LT1 |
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
| 4.2 Trình diễn (web demo) | W1 | W2 |
| 4.3 Kết quả định lượng | LT2 | TN (bảng, biểu đồ) |
| 4.4 Phân tích kết quả, giới hạn | L2 | L1, TN |
| Kết luận, hướng phát triển | L2 | L1 |
| Hình pipeline, hai tầng quyết định, chia dữ liệu | LT1 | |
| Hình phân cụm, gán, lộ trình | LT2 | |
| Hình lưu đồ một đợt, độ tin cậy | LT3 | |
| Sơ đồ BPMN | L1 | |
| Ghép Chương 1, 2, 4, Kết luận | L1 | |
| Ghép Chương 3 | W2 | |
| Định dạng tiểu luận, tài liệu tham khảo, phụ lục | W1 | Mỗi người gửi tài liệu mình trích dẫn |
| Slide | L2 | Mỗi người làm slide phần mình |

---

## 4. Chuỗi bàn giao

Người trước làm xong thì bàn giao. Người sau xác nhận "đã nhận" trong ngày.

| Bước | Người giao | Bàn giao gì | Cho ai | Hạn |
|---|---|---|---|---|
| 1 | TN | Repo, cấu trúc thư mục, quy định chung | Cả nhóm | 15/12 |
| 2 | TN | Dữ liệu mẫu: vài ngày đơn của một trạm, có tọa độ, có vài ca lỗi | W1, W2 | 16/12 |
| 3 | TN, W2 | Thống nhất giao diện các hàm `phan_vung`, `chia_don`, `du_bao`, `tinh_gio_giao` và định dạng đầu ra | Cả tổ IT | 17/12 |
| 4 | L2 | Quy tắc hạn giao có nguồn | TN, LT1 | 17/12 |
| 5 | TN | Dữ liệu sạch, nhãn trễ và thống kê hiện trạng | L1 | 17/12 |
| 6 | TN | Danh sách cột dữ liệu sạch, tham số ước lượng | LT1, L2 | 21/12 |
| 7 | TN | Thuật toán và mô hình đã chạy thật, cấu hình (`Z`, `β`, `λ`, mô hình dự báo được chọn), sai số bộ đánh giá (cấu hình sơ bộ; tham số chốt trên validation 26/12) | LT2, LT3 | 24/12 |
| 8 | W2 | Khung chạy lại với thuật toán giả | W1, LT3 | 23/12 |
| 9 | TN | Hàm thật của A, B, dự báo và bộ đánh giá | W2 | 28/12 |
| 10 | TN | Bảng kết quả, biểu đồ, kết quả các kịch bản (sơ bộ 04/01, đầy đủ 05/01) | LT2, L1, L2 | 05/01 |
| 11 | W2 | Hệ thống tích hợp hoàn chỉnh, README | Cả nhóm | 31/12 |
| 12 | Cả nhóm | Phần viết của mình: gửi người ghép trước hạn nộp chương (Chương 1: 18/12, Chương 2: 24/12, Chương 3: 31/12, Chương 4: 07/01) | L1 (Chương 1, 2, 4), W2 (Chương 3) | theo chương |
| 13 | L1 | Bản ghép toàn bài | W1 (định dạng) | 08/01 |

**Cách bàn giao:** đẩy lên repo hoặc thư mục Drive chung, nhắn vào nhóm chat: đã xong gì, nằm ở đâu, lưu ý gì.

---

## 5. Kế hoạch theo ngày

Xem [Deadline.md](Deadline.md): kế hoạch 4 tuần theo từng ngày, các mốc bắt buộc và hạn chót của từng người.

---

## 6. Minh chứng nộp trên Courses

| Hạng mục | Người chịu trách nhiệm |
|---|---|
| Tiểu luận | L1 (ghép Chương 1, 2, 4), W2 (ghép Chương 3), W1 (định dạng, phụ lục) |
| Slide | L2 |
| Mã nguồn | W2 (khung chạy lại, tích hợp), TN (dữ liệu, thuật toán, mô hình, bộ đánh giá) |
| Dữ liệu | TN (hướng dẫn tải LaDe, script làm sạch, cấu hình tham số, seed); không nộp lại file gốc vì dữ liệu lớn và có giấy phép riêng |
| Kiểm thử | W2 |
| Thực nghiệm | TN (cấu hình, kết quả chạy), LT1 (kịch bản), LT2 (bảng kết quả trong báo cáo) |
| Web demo | W1 |

---

## 7. Quy tắc làm việc nhóm

- **Mỗi việc chỉ có 1 người chịu trách nhiệm**; người cung cấp đầu vào không cùng viết.
- **Chỉ TN làm sạch, sửa dữ liệu và chạy thực nghiệm.** Ai cần số liệu thì nhắn TN, không tự chạy riêng.
- **Phân biệt rõ ba loại thông tin:** lấy thẳng từ dữ liệu, ước lượng từ dữ liệu, quy tắc nhóm đặt (chỉ có hạn giao). Mọi bảng, hình, đoạn viết phải ghi rõ loại.
- **Lý thuyết bám cấu hình thật:** LT1–LT3 chỉ viết chi tiết những phương pháp TN xác nhận có chạy (xác nhận 23–24/12).
- **Hình vẽ thống nhất:** cùng công cụ (draw.io), cùng bảng màu, cùng tên gọi (Bài toán A, Bài toán B, dự báo, `p_o`, trạm, khu, AOI, đợt). LT1 dựng mẫu trước 22/12.
- **Họp nhanh hằng ngày** 15 phút, online, TN chủ trì: đã làm gì, sẽ làm gì, đang vướng gì.
- **Báo cáo viết chung** trên Google Docs theo mục lục 4 chương từ 15/12; mỗi mục ghi tên người phụ trách.
- **Code:** mỗi người làm trên nhánh riêng; TN duyệt trước khi gộp.
- **Mỗi tuần 1 chương: nộp thứ Sáu** (18/12, 25/12, 01/01, 08/01), **thứ Bảy, Chủ nhật sửa, thứ Hai báo cáo thầy** (21/12, 28/12, 04/01, 11/01). Lịch từng ngày: [Deadline.md](Deadline.md), [Theo_doi_deadline.xlsx](Theo_doi_deadline.xlsx).
- **Trễ hạn:** báo ngay cho TN trong ngày.
- **Thuyết trình:** mỗi người trình bày phần mình phụ trách.
