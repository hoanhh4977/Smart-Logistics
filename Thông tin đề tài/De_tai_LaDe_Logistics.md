# ĐẶC TẢ BÀI TOÁN

## PHÂN VÙNG VÀ ĐIỀU PHỐI SHIPPER CHẶNG CUỐI KẾT HỢP DỰ BÁO NGUY CƠ GIAO TRỄ TRONG THƯƠNG MẠI ĐIỆN TỬ

**Trường hợp nghiên cứu:** mạng giao hàng chặng cuối của Cainiao (Alibaba), bộ dữ liệu công khai LaDe
**Nhóm:** 8 thành viên (6 IT, 2 Logistics)
**Trụ cột Smart Logistics:** Tối ưu hóa động (trọng tâm), Dự báo dựa trên AI (đầu vào ưu tiên cho điều phối), kết hợp Tự động hóa (xử lý ngoại lệ, lập lại phương án khi có biến động)

> Sơ đồ tổng quan: [So_do_pipeline_tong_quan.png](So_do_pipeline_tong_quan.png). Phân công: [Phan_cong_nhom.md](Phan_cong_nhom.md).

> **Nguyên tắc dữ liệu:** mọi đơn, vị trí, shipper, thời điểm nhận hàng và thời điểm giao đều là **dữ liệu thật** của LaDe. Nhóm **không sinh dữ liệu giả**. Các tham số vận hành (tốc độ, thời gian giao mỗi điểm, sức chứa, ca làm, số shipper) được **ước lượng từ dữ liệu thật**, không tự đặt.

---

## 1. Tóm tắt bài toán

| Thành phần | Nội dung |
|---|---|
| **Vấn đề** | Ở chặng cuối, đơn có trễ hay không phụ thuộc nhiều vào cách điều phối shipper: khu giao của mỗi shipper rộng hẹp không đều, shipper quá tải, đơn sắp hết hạn không được ưu tiên |
| **Bài toán A** | **Phân vùng giao hàng và phân bổ shipper:** chia vùng phục vụ của một trạm giao hàng thành các khu cân bằng tải, quyết định mỗi khu cần bao nhiêu shipper (theo tháng) |
| **Bài toán B** | **Phân cụm đơn hàng và giao cho shipper:** mỗi đợt giao trong ngày, trong từng khu, chia các đơn cần giao thành nhóm, mỗi nhóm giao cho một shipper, ưu tiên đơn sắp hết hạn và đơn có nguy cơ trễ cao |
| **Thành phần dự báo** | Mô hình học máy ước lượng **xác suất trễ `p_o`** của mỗi đơn ngay khi trạm nhận đơn, trước khi điều phối. `p_o` dùng để (1) xếp ưu tiên trong bài toán B, (2) dự kiến số đơn nguy cơ cao của đợt sau |
| **Phạm vi** | Thành phố chính: **Thượng Hải** (LaDe-D). Kiểm tra khái quát: **Hàng Châu**. Nhóm đóng vai bộ phận điều phối của trạm giao hàng |
| **Đầu ra** | A: bản đồ các khu và số shipper mỗi khu. B: danh sách đơn và thứ tự giao của từng shipper trong mỗi đợt, các đơn dời sang đợt sau |
| **Cách giải** | A: phân cụm có trọng số nhu cầu kết hợp bài toán gán có ràng buộc cân bằng tải. B: phân cụm có ràng buộc sức chứa, ưu tiên theo hạn giao và `p_o`, xếp thứ tự giao bằng OR-Tools. Dự báo: phân loại nhị phân (mô hình cây kết hợp), hiệu chỉnh xác suất |
| **Đối chứng** | **Cách làm thật của Cainiao** ghi trong dữ liệu: khu giao thật của từng shipper (A) và cách chia đơn, thứ tự giao thật (B). Thêm đối chứng theo quy tắc: chia xoay vòng; và phương pháp định tuyến kinh điển: thuật toán tiết kiệm Clarke–Wright (B) |
| **Chỉ số chính** | Tỷ lệ đơn giao trễ; chỉ số phụ: tổng km, độ lệch tải giữa các shipper, số đơn tồn |
| **Dữ liệu** | LaDe (Cainiao), phần giao hàng LaDe-D, 6 tháng, dữ liệu thật đã ẩn danh. Hugging Face `Cainiao-AI/LaDe` |

---

## 2. Bối cảnh nghiệp vụ

### 2.1. Quy trình hiện tại (AS-IS)

Cainiao là mạng logistics của Alibaba. Hàng về **trạm giao hàng**; mỗi trạm phục vụ một vùng (`region_id`), chia thành nhiều **AOI** (khu nhà, tòa văn phòng, trường học..., `aoi_id`). Mỗi shipper phụ trách một số AOI cố định, nhận hàng tại trạm (`accept_time`) rồi đi giao (`delivery_time`).

Khác với dữ liệu không có shipper, LaDe **ghi lại cách làm thật**: shipper nào giao đơn nào, lúc nào, ở đâu. Vì vậy AS-IS được **đo từ dữ liệu**, không phải giả định:

| Bước | Ai thực hiện | Cách làm hiện tại (đo từ dữ liệu) | Vấn đề cần kiểm chứng |
|---|---|---|---|
| 1. Hàng về trạm | Trạm | Shipper nhận đơn tại trạm, thời điểm `accept_time` | Lượng đơn dao động theo giờ, ngày, mùa |
| 2. Chia khu | Quản lý trạm | Mỗi shipper giữ một tập AOI cố định (suy ra từ đơn thật) | Tải giữa các shipper lệch nhau; khu rộng làm shipper chạy xa |
| 3. Chia đơn | Quản lý trạm | Đơn thuộc AOI nào thì giao cho shipper của AOI đó | Không cân tải theo ngày; shipper quá tải thì đơn chờ |
| 4. Giao hàng | Shipper | Thứ tự giao thật theo `delivery_time` | Đơn nhận muộn trong ngày dễ bị giao trễ |
| 5. Ghi nhận | Hệ thống | `delivery_time` so với hạn giao (mục 4.3) | Chỉ biết trễ sau khi đã trễ |

**Bằng chứng vấn đề** (TN thống kê, L1 đưa vào mục 1.2): tỷ lệ trễ theo trạm, AOI, giờ nhận; phân bố số đơn mỗi shipper mỗi ngày; độ lệch tải giữa các shipper cùng trạm; quan hệ giữa tải của shipper và tỷ lệ trễ.

### 2.2. Quy trình đề xuất (TO-BE)

```
                  Dữ liệu lịch sử (nhu cầu theo AOI)
                                 │
                                 ▼
          [Bài toán A] Phân vùng + phân bổ shipper    (đầu mỗi tháng,
                                 │                     hoặc khi nhu cầu lệch nhiều)
                                 ▼
                   Bản đồ khu + số shipper mỗi khu
                                 │
   Đơn về trạm (accept_time) ─► [Dự báo] p_o ─────►│
   Đơn tồn từ đợt trước ──────────────────────────►│
   Shipper có mặt hôm nay ────────────────────────►│
                                 ▼
          [Bài toán B] Phân cụm đơn + giao cho shipper   (mỗi đợt giao)
                                 │
                                 ▼
       Lộ trình từng shipper; đơn không kịp → dời đợt sau, ưu tiên đợt sau
                                 │
                                 ▼
               Quản lý trạm duyệt ─► Shipper giao ─► Ghi nhật ký
```

**Các bên tham gia:**

| Vai trò | Trong hệ thống |
|---|---|
| Khách | Người nhận hàng (vị trí AOI trong dữ liệu) |
| Quản lý trạm | Duyệt bản đồ khu (A) và phương án chia đơn (B); xử lý ngoại lệ |
| Shipper | Nhận danh sách đơn, giao theo thứ tự đề xuất |
| Hệ thống điều phối | Tính phương án A, B; lập lại phương án khi có biến động; ghi nhật ký |

Hệ thống **đề xuất phương án**, quản lý trạm là người duyệt.

### 2.3. Quan hệ giữa các thành phần

| | Bài toán A | Bài toán B |
|---|---|---|
| Tầng quyết định | Chiến thuật | Vận hành |
| Tần suất | Đầu tháng, hoặc khi nhu cầu lệch quá ngưỡng | Mỗi đợt giao trong ngày |
| Dữ liệu dùng | Nhu cầu **lịch sử** theo AOI | Đơn **trong đợt** và đơn tồn |
| Đầu ra cho bên kia | Ranh giới khu, tỷ lệ shipper mỗi khu → đầu vào của B | Số đơn tồn, tải thực tế từng khu → tín hiệu để A lập lại vùng |

Thành phần dự báo chạy ngay khi trạm nhận đơn và trả `p_o` cho B. Mỗi thành phần có đối chứng và chỉ số riêng, chạy và đánh giá độc lập được. Đóng góp của dự báo được đo bằng cách chạy B **có** và **không có** `p_o` (mục 6.5).

---

## 3. Phát biểu bài toán

### 3.1. Bài toán A: Phân vùng giao hàng và phân bổ shipper

**Phát biểu hình thức** (cho một trạm)

- **Đơn vị không gian** `u ∈ U`: các AOI thuộc vùng phục vụ của trạm, có tọa độ tâm `(lat_u, lng_u)` (trung bình tọa độ các đơn thật của AOI) và nhu cầu `d_u` (số đơn thật trung bình mỗi ngày trên tập train).
- **Biến quyết định:** `x_uz = 1` nếu AOI `u` thuộc khu `z`, với `z = 1..Z`; `n_z` là số shipper của khu `z`.
- **Mục tiêu:** khu gọn, tức tổng khoảng cách có trọng số nhu cầu tới tâm khu nhỏ nhất:
  `min Σ_u Σ_z d_u · dist(u, c_z) · x_uz`
- **Ràng buộc:**
  - Mỗi AOI thuộc đúng một khu: `Σ_z x_uz = 1`. **Không tách AOI** (một AOI là một khu nhà hoặc tòa nhà).
  - Cân bằng tải: `(1 − β) · D/Z ≤ Σ_u d_u · x_uz ≤ (1 + β) · D/Z`, với `D = Σ d_u`, `β` là độ lệch cho phép (mặc định 0,15).
  - Phân bổ shipper: `n_z ≥ 1`, `Σ_z n_z = K`, `n_z` tỷ lệ với tải của khu (làm tròn theo phương pháp phần dư lớn nhất). `K` là **số shipper thật** của trạm (mục 4.4).
- **Điều kiện lập lại vùng:** đầu mỗi tháng, hoặc khi tải thực tế của một khu lệch quá `γ` (mặc định 30%) so với tải thiết kế trong 7 ngày liên tiếp.

**Bảng đặc tả**

| Thành phần | Nội dung |
|---|---|
| **Đầu vào** | Danh sách AOI có tọa độ và nhu cầu; số khu `Z`; số shipper `K`; tham số `β`. Hợp lệ khi mọi AOI có tọa độ và `d_u ≥ 0` |
| **Trạng thái** | Bản đồ khu đang dùng, tải thiết kế và tải thực tế 7 ngày gần nhất của mỗi khu |
| **Điều kiện kích hoạt** | Đầu tháng; hoặc tải lệch quá `γ`; hoặc `K` thay đổi |
| **Đầu ra** | Khu của từng AOI, tâm khu, tải thiết kế, số shipper mỗi khu, chỉ số chất lượng phân vùng |
| **Mục tiêu** | Khu gọn và cân bằng tải |
| **Ràng buộc** | Như trên; cân bằng tải là **bắt buộc**, độ gọn là **tiêu chí chọn** giữa các phương án khả thi |
| **Ngoại lệ** | AOI thiếu tọa độ; AOI mới chưa có trong train; không cân bằng được với `β` hiện tại; `K < Z` |

### 3.2. Bài toán B: Phân cụm đơn hàng và giao cho shipper

**Phát biểu hình thức** (cho một khu `z`, đợt giao `w` bắt đầu lúc `t_w`)

- **Đợt giao:** shipper xuất phát từ trạm theo các đợt trong ngày. Số đợt và giờ bắt đầu mỗi đợt được **đọc từ dữ liệu** (các đỉnh của phân bố `accept_time` thật, ví dụ 2–3 đợt/ngày); TN chốt trên tập train.
- **Đơn cần giao** `o ∈ O_zw`: đơn có `accept_time ≤ t_w` chưa giao, gồm cả đơn tồn. Mỗi đơn có tọa độ, hạn giao `h_o` (mục 4.3), **độ gấp** `s_o = h_o − t_w` (số giờ còn lại; âm là đã trễ) và **nguy cơ trễ** `p_o` do thành phần dự báo trả về.
- **Shipper** `k ∈ S_zw`: shipper có mặt trong ngày (theo dữ liệu thật), sức chứa `Q` đơn mỗi đợt, thời lượng đợt `H_w` giờ, xuất phát và quay về trạm.
- **Biến quyết định:** `y_ok = 1` nếu đơn `o` giao cho shipper `k` trong đợt `w`; đơn không được gán thì dời sang đợt sau.
- **Mục tiêu** (theo thứ tự ưu tiên):
  1. Ít đơn trễ nhất: ưu tiên các đơn mà dời sang đợt sau thì chắc chắn trễ, rồi đến `s_o` nhỏ.
  2. Tổng quãng đường nhỏ nhất.
  3. Tải giữa các shipper cân bằng.

  Gộp thành: `min Σ_o (1 − Σ_k y_ok) · P(s_o, p_o) + λ · Σ_k L_k`, với `L_k` là quãng đường của shipper `k` và `P(s_o, p_o)` là phạt khi dời đơn:
  - `P = M` (rất lớn) nếu `h_o < t_{w+1}`: dời là chắc chắn trễ.
  - `P = p_o / s_o` trong các trường hợp còn lại: đơn còn ít giờ và có nguy cơ cao thì phạt lớn hơn.
  - Phương án không dùng dự báo thay `p_o` bằng một hằng số, để so sánh.
- **Ràng buộc:**
  - Mỗi đơn giao cho nhiều nhất một shipper: `Σ_k y_ok ≤ 1`.
  - Sức chứa: `Σ_o y_ok ≤ Q`.
  - Thời lượng đợt: `T_k = L_k / v + t_dv · Σ_o y_ok ≤ H_w`.
- **Đơn trễ:** đơn có thời điểm giao (tính theo mục 6.5) sau `h_o`.

**Bảng đặc tả**

| Thành phần | Nội dung |
|---|---|
| **Đầu vào** | Đơn cần giao của khu; shipper có mặt; tham số `Q, H_w, v, t_dv` (ước lượng từ dữ liệu). Đơn hợp lệ khi có `order_id`, tọa độ, `accept_time` |
| **Trạng thái** | Danh sách đơn tồn và số lần đã bị dời của mỗi đơn; shipper có mặt hôm nay |
| **Điều kiện kích hoạt** | Đầu mỗi đợt; hoặc có sự kiện giữa đợt: shipper nghỉ đột xuất |
| **Đầu ra** | Danh sách đơn và thứ tự giao của từng shipper; đơn bị dời và lý do; chỉ số của đợt |
| **Mục tiêu** | Như trên |
| **Ràng buộc** | Sức chứa, thời lượng đợt là **bắt buộc**; độ gấp, quãng đường, cân bằng tải là **tiêu chí chọn** |
| **Ngoại lệ** | Đơn thiếu tọa độ; đơn thuộc AOI ngoài các khu; tổng nhu cầu vượt năng lực khu; bộ giải quá thời gian; thiếu `p_o` (mục 6.6) |

---

## 4. Đầu vào

### 4.1. Dữ liệu nguồn: LaDe

**LaDe** (Last-mile Delivery dataset) do Cainiao công bố năm 2023: khoảng 10,7 triệu kiện hàng, khoảng 21 nghìn shipper, 6 tháng, 5 thành phố (Thượng Hải, Hàng Châu, Trùng Khánh, Cát Lâm, Yên Đài). Gồm hai phần: LaDe-P (lấy hàng) và **LaDe-D (giao hàng)**. Đề tài dùng **LaDe-D**.

- **Tải về:** https://huggingface.co/datasets/Cainiao-AI/LaDe (định dạng CSV; chỉ cần `delivery/delivery_sh.csv` (228 MB) và `delivery/delivery_hz.csv` (287 MB); tải bằng `python -m src.download --city sh`).
- **Bài báo:** https://arxiv.org/abs/2306.10675
- **Giấy phép:** dùng phi thương mại (bài báo ghi CC BY-NC 4.0); phù hợp đồ án.

| Trường (LaDe-D) | Ý nghĩa | Dùng để |
|---|---|---|
| `order_id` | Mã đơn (ẩn danh) | Định danh đơn |
| `courier_id` | Mã shipper (ẩn danh) | Khu giao thật, cách chia đơn thật, số shipper thật mỗi ngày |
| `region_id` | Mã vùng | Vùng phục vụ của trạm |
| `aoi_id`, `aoi_type` | Mã và loại khu (khu dân cư, văn phòng, trường học...) | Đơn vị không gian của bài toán A; đặc trưng dự báo |
| `lng`, `lat` | Tọa độ điểm giao | Vị trí đơn, tâm AOI |
| `accept_time`, `accept_gps_lng/lat` | Thời điểm và vị trí shipper nhận hàng tại trạm | Thời điểm đơn về trạm; vị trí trạm |
| `delivery_time`, `delivery_gps_lng/lat` | Thời điểm và vị trí giao thật | Nhãn trễ; thứ tự giao thật; ước lượng tốc độ |
| `ds` | Ngày, dạng `MMDD` | Chia dữ liệu theo thời gian |

Thời gian có dạng `MM-DD HH:MM:SS`, **không có năm**, nên không xác định được thứ trong tuần.

Bộ dữ liệu còn có mạng đường (`road-network/roads.csv`) và quỹ đạo GPS của shipper (20 giây một điểm), dùng ở phần "nếu kịp".

**Làm sạch:** bỏ đơn thiếu `accept_time` hoặc `delivery_time`; bỏ đơn có `delivery_time < accept_time`; bỏ tọa độ ngoài thành phố; bỏ shipper có quá ít đơn (ngưỡng TN chốt); chuẩn hóa tên cột giữa các file thành phố (các file có thể khác nhau đôi chút). **Kiểm tra giả thuyết:** mỗi shipper chủ yếu hoạt động trong một `region_id`; nếu đúng, coi mỗi `region_id` là vùng phục vụ của một trạm.

### 4.2. Dữ liệu dùng cho từng thành phần

| Thành phần | Dữ liệu thật dùng | Lấy từ | Phần không lấy trực tiếp từ dữ liệu |
|---|---|---|---|
| **Dự báo** | Mọi đơn của thành phố trong 6 tháng | Nhãn: `delivery_time` so với `h_o`. Đặc trưng: `aoi_id`, `aoi_type`, `region_id`, `accept_time`, tọa độ, tải của trạm | **Quy tắc hạn giao** `h_o` (mục 4.3) |
| **Bài toán A** | AOI và số đơn thật mỗi AOI mỗi ngày; khu giao thật của từng shipper làm đối chứng | `aoi_id`, `lng`, `lat`, `ds`, `courier_id` | **Không có** |
| **Bài toán B** | Đơn thật trong tập test: vị trí, thời điểm về trạm, `p_o`; shipper có mặt thật mỗi ngày | `order_id`, `lng`, `lat`, `accept_time`, `courier_id`, `ds` | **Không có tham số tự đặt**; `v`, `t_dv`, `Q`, `H_w` ước lượng từ dữ liệu (mục 4.4) |

**Đánh giá trên dữ liệu thật hoàn toàn:**
- Chất lượng dự báo (PR-AUC, Brier) so với nhãn trễ thật.
- Độ cân bằng tải và độ gọn của khu đề xuất so với **khu thật** của Cainiao.
- Kết quả thật của cách làm AS-IS: tỷ lệ trễ, số đơn mỗi shipper, thứ tự giao.

**Phải tính lại (không sinh dữ liệu):** khi áp dụng cách điều phối mới, thời điểm giao của từng đơn chưa từng xảy ra ngoài thực tế. Nhóm **tính lại** thời điểm giao bằng mô hình thời gian di chuyển ước lượng từ dữ liệu thật (mục 4.4), trên đơn thật và vị trí thật. Để công bằng, **cách làm thật cũng được tính lại bằng đúng mô hình đó** rồi so với kết quả thật, nhằm đo sai số của bộ đánh giá (mục 6.5).

### 4.3. Hạn giao và định nghĩa đơn trễ

LaDe-D **không có trường hạn giao**. Nhóm dùng một quy tắc nghiệp vụ, **đã chốt ngày 17/12/2026** (trước khi xem tập test):

- **Quy tắc: giao trong 3 giờ kể từ lúc trạm nhận đơn**, tức `h_o = accept_time + 3 giờ`.
- **Đơn trễ:** `delivery_time > h_o`.
- **Lý do chọn** (số liệu từ `notebooks/01_EDA_LaDe.ipynb`, Thượng Hải, toàn bộ 6 tháng): 99,6% đơn được giao trong ngày nhận và trung vị thời gian giao là 1,2 giờ, nên quy tắc "giao trong ngày" (nhận trước 16:00, giao trước 21:00) chỉ cho tỷ lệ trễ khoảng 1%, không còn gì để cải thiện. Quy tắc theo số giờ cho tỷ lệ trễ:

  | Quy tắc | Tỷ lệ trễ |
  |---|---|
  | Giao trong ngày (16:00 / 21:00) | 1,1% |
  | Giao trong 2 giờ | 24,5% |
  | **Giao trong 3 giờ (chọn)** | **12,8%** |
  | Giao trong 4 giờ | 8,1% |
  | Giao trong 5 giờ | 5,6% |

  Với 3 giờ, tỷ lệ trễ nằm trong khoảng hợp lý (5–30%) và khác biệt rõ giữa các trạm (trạm 42 khoảng 3%, trạm 45 khoảng 40%).
- L2 tìm căn cứ cho quy tắc (cam kết giao nhanh trong vài giờ của Cainiao và các hãng giao hàng đô thị, các bài báo về giao hàng trong ngày) và đưa vào mục 1.5.
- **Phân tích độ nhạy:** chạy lại với 2 giờ và 4 giờ, kiểm tra thứ hạng giữa đề xuất và đối chứng có đổi không.
- **Phương án dự phòng:** nếu quy tắc trên không cho nhãn hợp lý, chuyển sang LaDe-P, nơi mỗi đơn có khung giờ bắt buộc thật (`time_window_start`, `time_window_end`). Toàn bộ pipeline giữ nguyên, chỉ đổi "giao" thành "lấy hàng".
  - **Hạn chế đã kiểm tra (18/12/2026, LaDe-P Thượng Hải, 01/06–31/08):** khung giờ phần lớn rộng 2 giờ, nhưng chỉ **2,7%** đơn lấy hàng sau khung giờ, tức cùng vấn đề với quy tắc "giao trong ngày" (quá ít đơn trễ để cải thiện). Ngoài ra mã shipper của LaDe-P và LaDe-D không khớp nhau (shipper trùng mã lại lấy hàng ở trạm khác), nên không ghép được hai phần theo shipper. Phương án dự phòng này chỉ dùng khi bắt buộc.

### 4.4. Tham số vận hành: ước lượng từ dữ liệu thật

| Tham số | Ký hiệu | Cách ước lượng |
|---|---|---|
| Vị trí trạm | hub | Trung vị tọa độ `accept_gps_lng/lat` của các đơn thuộc trạm (shipper nhận hàng tại trạm) |
| Số shipper mỗi ngày | `K_D` | Số `courier_id` khác nhau có giao đơn trong ngày `D` ở trạm |
| Số shipper thường trực | `K` | Trung vị của `K_D` trên tập train, dùng cho bài toán A |
| Tốc độ di chuyển | `v` | Hồi quy trên các cặp đơn giao liên tiếp của cùng shipper: `Δt = t_dv + ρ · khoảng_cách / v` |
| Thời gian giao mỗi điểm | `t_dv` | Hệ số chặn của hồi quy trên |
| Hệ số đường vòng | `ρ` | Quãng đường theo quỹ đạo GPS so với đường chim bay (nếu không dùng quỹ đạo, gộp vào `v`) |
| Sức chứa mỗi đợt | `Q` | Phân vị 95 số đơn thật một shipper giao trong một đợt |
| Thời lượng đợt | `H_w` | Từ giờ bắt đầu đợt `w` đến giờ bắt đầu đợt sau (đợt cuối: đến 21:00) |
| Khoảng chờ trước khi xuất phát | `t_cho(trạm, w)` | Theo từng trạm và từng đợt, trên tập train: trung vị của (giờ giao đơn đầu tiên của chuyến − giờ nhận muộn nhất của chuyến − thời gian chặng đầu theo mô hình `khoảng_cách / v + t_dv`). Thay cho `t_cb` chung (thời gian chuẩn bị đầu chuyến), không giới hạn trên |

**Vì sao cần `t_cho`:** shipper không đi giao ngay sau khi nhận hàng xong, và khoảng chờ khác nhau theo trạm và theo giờ. Trên tập train (`notebooks/03_tham_so.ipynb` mục 6b, `notebooks/04_phan_tich_tre.ipynb` mục 6), `t_cho` ở đợt 1 khoảng 10 phút (trạm 42), 22 (trạm 8), 29 (trạm 87), 30 (trạm 71), 37 phút (trạm 45); về chiều gần 0. Dữ liệu không cho biết shipper làm gì trong khoảng này. Nếu bộ đánh giá cho shipper xuất phát ngay đầu đợt với một thời gian chuẩn bị chung, các phương án mới sẽ giảm trễ buổi sáng **chỉ nhờ giả định**. Kiểm chứng trên val: dùng `t_cho` thay `t_cb` chung làm lệch tỷ lệ trễ theo trạm giảm từ 4,4 xuống 3,9 điểm %. Vì vậy `t_cho` được giữ nguyên như thực tế và **áp dụng như nhau cho mọi phương án**, kể cả cách làm thật khi tính lại; đề tài chỉ cải thiện phần chia đơn và xếp lộ trình. TN ước lượng lại `t_cho` trong `notebooks/03_tham_so.ipynb` và lưu vào `tham_so.json`.

Mọi kết luận kèm **phân tích độ nhạy**: thay `v`, `t_dv`, `Q`, `t_cho` ±20%, kiểm tra thứ hạng giữa các phương án có đổi không.

### 4.5. Quy mô

Đơn vị nghiên cứu là **trạm** (`region_id`). Phạm vi chính là **5 trạm nhiều đơn nhất của Thượng Hải, đếm trên tập train** (01/06–31/08), để việc chọn trạm không dùng thông tin của tập validation và test. Sau đó chạy lại trên vài trạm của Hàng Châu để kiểm tra khái quát. Không nhân đơn, không bớt đơn.

| Trạm (`region_id`) | Số đơn (train) | Số shipper (train) | Số AOI (train) | Tỷ lệ trễ 3 giờ (train) |
|---|---|---|---|---|
| 42 | 37.029 | 26 | 248 | 2,7% |
| 87 | 31.004 | 42 | 455 | 13,5% |
| 71 | 27.471 | 39 | 477 | 23,1% |
| 8 | 26.971 | 23 | 256 | 8,9% |
| 45 | 26.657 | 27 | 513 | 38,9% |

*Chốt 17/12/2026; sửa ngày 18/12/2026: bản đầu chọn theo số đơn cả 6 tháng nên có trạm 29 (xếp thứ 6 nếu chỉ đếm train), được thay bằng trạm 71.*

Năm trạm có mức trễ trải đều từ khoảng 3% đến khoảng 39%, đủ để xem phương pháp có tác dụng ở cả trạm đang làm tốt lẫn trạm đang trễ nhiều. Khoảng 89% shipper chỉ làm ở một trạm, nên mỗi trạm được giải độc lập. Tỷ lệ trễ của trạm 87 giảm dần theo thời gian (13,5% train, 10,4% validation, 6,1% test), cần lưu ý khi hiệu chỉnh mô hình dự báo.

### 4.6. Ví dụ đầu vào

Bài toán A, một AOI:

```json
{ "aoi_id": "aoi_1532", "aoi_type": 1, "lat": 31.2304, "lng": 121.4737, "nhu_cau_ngay": 18.6 }
```

Bài toán B, một đơn cần giao:

```json
{
  "order_id": "8812031",
  "tram": "region_42",
  "khu": 3,
  "aoi_id": "aoi_1532",
  "accept_time": "06-14 08:12",
  "han_giao": "06-14 11:12",
  "do_gap_gio": 1.8,
  "nguy_co_tre": 0.27,
  "lat": 31.2311, "lng": 121.4742,
  "so_lan_bi_doi": 0
}
```

*Giá trị minh họa; định dạng thời gian thật theo dữ liệu.*

---

## 5. Đầu ra

### 5.1. Bài toán A

```json
{
  "tram": "region_42",
  "phien_ban_vung": "train_06_08",
  "trang_thai": "OK",
  "so_khu": 6,
  "tong_shipper": 18,
  "khu": [
    { "khu": 3, "tam": [31.231, 121.474], "so_aoi": 14,
      "tai_thiet_ke": 212.5, "so_shipper": 3 }
  ],
  "chi_so": { "do_lech_tai_CV": 0.08, "khoang_cach_tb_toi_tam_km": 0.9 }
}
```

### 5.2. Bài toán B

```json
{
  "tram": "region_42",
  "ngay": "06-14",
  "dot": 1,
  "khu": 3,
  "trang_thai": "OK",
  "phuong_an": [
    { "shipper": "c_1043", "don": ["p12", "p5", "p33"], "km": 14.2,
      "gio_lam": 3.6, "so_don": 41 }
  ],
  "don_doi_dot": [
    { "order_id": "91", "do_gap_gio": 2.5, "ly_do": "Vượt thời lượng đợt, còn 2,5 giờ đến hạn" }
  ],
  "chi_so": { "so_don_tre": 2, "tong_km": 61.8, "do_lech_tai_CV": 0.11 }
}
```

*Số liệu trong ví dụ là minh họa, chưa phải kết quả chạy.*

### 5.3. Ý nghĩa các trường chính

| Trường | Ý nghĩa | Ai dùng |
|---|---|---|
| `tai_thiet_ke` | Số đơn trung bình mỗi ngày dự kiến của khu | Quản lý trạm |
| `so_shipper` | Số shipper phân cho khu | Quản lý trạm |
| `do_lech_tai_CV` | Hệ số biến thiên của tải giữa các khu (A) hoặc giữa các shipper (B); càng nhỏ càng đều | Quản lý trạm, báo cáo |
| `phuong_an` | Danh sách đơn theo thứ tự giao của từng shipper | Shipper |
| `don_doi_dot` | Đơn dời sang đợt sau, kèm lý do; được ưu tiên ở đợt kế tiếp | Quản lý trạm |
| `trang_thai` | `OK`, `THIEU_TOA_DO`, `NGOAI_KHU`, `THIEU_NANG_LUC`, `PHUONG_AN_DU_PHONG` | Hệ thống, nhật ký |

Mỗi kết quả được ghi vào nhật ký (`outputs/logs/`) để truy vết.

---

## 6. Cách giải

### 6.1. Luồng xử lý tổng thể

```
 LaDe-D ─► Làm sạch, chọn trạm ─► Hạn giao, nhãn trễ ─► Ước lượng v, t_dv, Q, đợt, vị trí trạm
                                                                   │
             ┌─────────────────────────────────────────────────────┘
             ▼
   Nhu cầu AOI (train) ─► [A] Phân vùng + phân bổ shipper ─► Bản đồ khu
   Đơn train ─► [Dự báo] huấn luyện, hiệu chỉnh xác suất ─► p_o cho mỗi đơn
                                                                   │
             ┌─────────────────────────────────────────────────────┘
             ▼
   Chạy lại từng đợt (test): đơn về trạm (kèm p_o) + đơn tồn ─► [B] Chia đơn, xếp thứ tự giao
             │                                                   │
             │◄─────────── đơn dời đợt, tải thực tế ◄─────────────┘
             ▼
   Chỉ số (tỷ lệ trễ, km, độ lệch tải) ─► So sánh với cách làm thật ─► Web demo
```

### 6.2. Chia dữ liệu theo thời gian

Dữ liệu Thượng Hải kéo dài từ 01/05 đến 31/10 (184 ngày). **Tháng 5 gần như trống** (khoảng 675 đơn/ngày, so với 6.100 ở tháng 6 và 12.100 ở tháng 10), có lẽ do Cainiao đưa dần các trạm vào hệ thống, nên **không dùng tháng 5**.

| Tập | Khoảng thời gian | Dùng để |
|---|---|---|
| Train | 01/06 – 31/08 | Nhu cầu AOI cho bài toán A; ước lượng tham số vận hành; huấn luyện dự báo |
| Validation | 01/09 – 30/09 | Chọn `Z`, `β`, `λ`; chọn tham số và hiệu chỉnh xác suất của mô hình dự báo; đo sai số bộ đánh giá |
| Test | 01/10 – 31/10 | Đánh giá cuối, chỉ chạy một lần |

Số đơn tăng dần từ tháng 6 đến tháng 10, nên nhu cầu ở tập test cao hơn tập train; khi báo kết quả cần ghi rõ điều này.

Bài toán A chỉ dùng nhu cầu quá khứ; bài toán B mỗi đợt chỉ biết các đơn đã về trạm đến lúc đó.

### 6.3. Phương pháp cho bài toán A

| Bước | Cách làm |
|---|---|
| 1. Khởi tạo | K-means có trọng số nhu cầu (k-means++) trên tọa độ AOI, `Z` cụm |
| 2. Cân bằng | Cố định tâm, giải **bài toán gán có ràng buộc cân bằng tải** (MIP, OR-Tools CP-SAT hoặc PuLP) |
| 3. Lặp | Cập nhật tâm theo trọng số, lặp bước 2 đến khi gán không đổi hoặc đủ số vòng |
| 4. Phân bổ shipper | `n_z` tỷ lệ với tải, làm tròn bằng phần dư lớn nhất, mỗi khu ít nhất 1 shipper. Mỗi ngày, `K_D` shipper thật được chia theo cùng tỷ lệ |
| 5. Kiểm tra | Độ lệch tải, độ gọn; báo các khu không liền mạch để quản lý xem xét |
| Chọn `Z` | Quét `Z` trên validation, chọn giá trị cho tỷ lệ trễ thấp nhất (đánh đổi với tổng km) |

| Phương án so sánh | Vai trò |
|---|---|
| **Đối chứng: khu thật của Cainiao** (mỗi shipper giữ tập AOI mà họ giao nhiều nhất trên train) | Cách làm hiện tại, đo từ dữ liệu |
| K-means có trọng số, không ràng buộc cân bằng | Đo đóng góp của ràng buộc cân bằng |
| K-means + gán cân bằng tải (đề xuất) | Phương án chính |

### 6.4. Thành phần dự báo nguy cơ trễ

| Mục | Nội dung |
|---|---|
| Biến đích | `y_o = 1` nếu `delivery_time > h_o` (mục 4.3) |
| Thời điểm dự báo | Lúc trạm nhận đơn (`accept_time`), chỉ dùng thông tin có đến lúc đó (chống rò rỉ) |
| Đặc trưng | **Vị trí:** `aoi_id` (mã hóa), `aoi_type`, khoảng cách từ trạm đến AOI. **Thời gian:** giờ nhận, thứ trong tuần, số giờ còn lại đến hạn. **Tải:** số đơn trạm đã nhận trong ngày đến lúc đó, số đơn đang tồn, số shipper có mặt. **Lịch sử:** tỷ lệ trễ của AOI và của trạm, chỉ tính trên đơn đã hoàn tất trước đó |
| Không dùng | Đặc trưng của shipper (`courier_id`): bài toán B mới quyết định shipper nào giao, nên dự báo không được biết trước điều này |
| Mô hình | Đối chứng theo AOI (tỷ lệ trễ lịch sử của AOI), Logistic Regression, LightGBM hoặc CatBoost; xử lý mất cân bằng bằng trọng số lớp; tinh chỉnh bằng Optuna; hiệu chỉnh xác suất bằng Isotonic hoặc Platt trên validation |
| Dữ liệu | Mọi đơn của Thượng Hải (không chỉ các trạm được chọn) để có đủ mẫu; đánh giá riêng trên các trạm được chọn |
| Đầu ra | `p_o` đã hiệu chỉnh cho mỗi đơn |
| Dùng ở đâu | (1) Phạt `P(s_o, p_o)` của bài toán B; (2) dự kiến số đơn nguy cơ cao của đợt sau theo khu, để điều shipper giữa các khu từ trước |

### 6.5. Phương pháp cho bài toán B và cách đánh giá

| Bước | Cách làm |
|---|---|
| 1. Chọn đơn trong đợt | Đơn mà dời là chắc chắn trễ lên đầu; các đơn còn lại sắp theo phạt `P(s_o, p_o)` giảm dần, rồi theo số lần bị dời. Nếu tổng nhu cầu vượt năng lực khu, chỉ lấy phần đầu danh sách vừa năng lực |
| 2. Phân cụm có sức chứa | Chọn `|S_z|` tâm bằng k-means++ trên các đơn đã chọn; giải **bài toán gán có sức chứa** (MIP hoặc tham lam theo độ gấp + tìm kiếm cục bộ đổi đơn giữa các cụm) |
| 3. Xếp thứ tự giao | Mỗi cụm là một bài toán người du lịch (TSP) từ trạm: OR-Tools, giới hạn thời gian giải; dự phòng bằng láng giềng gần nhất + 2-opt |
| 4. Kiểm tra thời lượng | Nếu `T_k > H_w`, bỏ dần đơn có độ gấp lớn nhất của shipper đó sang danh sách dời, tính lại lộ trình |
| 5. Tính thời điểm giao | Shipper xuất phát lúc `t_w + t_cho(trạm, w)` (mục 4.4); đi theo lộ trình, mỗi điểm cộng thời gian di chuyển (`v`, `ρ`) và `t_dv`; so với `h_o` để biết trễ |
| 6. Cập nhật | Đơn dời: tăng `so_lan_bi_doi`, đưa vào đơn tồn đợt sau |
| Biến động trong đợt | Shipper nghỉ đột xuất: chia lại các đơn của shipper đó cho shipper còn lại trong khu, nếu không đủ thì mượn shipper từ khu kề có tải thấp nhất |

**Kiểm định bộ đánh giá (làm trên validation, trước mọi so sánh):** lấy cách chia đơn thật và thứ tự giao thật của Cainiao, tính lại thời điểm giao bằng bước 5 (có `t_cho`), rồi so với `delivery_time` thật: sai số tuyệt đối trung bình (phút) và chênh lệch tỷ lệ trễ. Sai số này được báo cáo cùng mọi kết quả.

| Phương án so sánh | Vai trò |
|---|---|
| **Đối chứng 1: cách làm thật** (kết quả thật trong dữ liệu) | Mốc thực tế |
| **Đối chứng 2: cách làm thật, tính lại bằng bộ đánh giá** | So sánh công bằng với các phương án mới |
| Đối chứng 3: chia xoay vòng theo thứ tự về trạm, không xét độ gấp | Đối chứng theo quy tắc đơn giản |
| Đối chứng 4: thuật toán tiết kiệm Clarke–Wright (VRP), cùng đơn đã chọn ở bước 1 | So sánh cách chia đơn đề xuất (phân cụm trước, tìm đường sau) với phương pháp định tuyến xe kinh điển |
| Phân cụm có sức chứa, không xét độ gấp | Đo đóng góp của ưu tiên độ gấp |
| Phân cụm có sức chứa + độ gấp, **không** dùng `p_o` | Đo đóng góp của dự báo |
| Phân cụm có sức chứa + độ gấp + `p_o` (đề xuất) | Phương án chính |
| Như trên nhưng dùng nhãn trễ thật thay cho `p_o` | Mức trần: lợi ích tối đa nếu dự báo hoàn hảo |

Mọi phương án dùng cùng đơn, cùng shipper có mặt, cùng bộ đánh giá và cùng bước xếp thứ tự giao, để chênh lệch chỉ đến từ cách phân vùng và chia đơn.

**Đối chứng 4: thuật toán tiết kiệm Clarke–Wright** (Clarke & Wright, 1964), phương pháp kinh điển cho bài toán định tuyến xe có sức chứa (CVRP):

1. Bước 1 (chọn đơn trong đợt) giữ nguyên như phương án đề xuất, để hai phương án nhận cùng danh sách đơn.
2. Khởi tạo mỗi đơn một chuyến riêng: trạm → đơn → trạm.
3. Tính mức tiết kiệm khi ghép hai đơn `i`, `j` vào cùng chuyến: `s(i, j) = d(trạm, i) + d(trạm, j) − d(i, j)`; sắp các cặp theo `s` giảm dần.
4. Lần lượt ghép hai chuyến có `i`, `j` ở đầu hoặc cuối chuyến, nếu chuyến mới không vượt sức chứa `Q`, không vượt thời lượng đợt `H_w` và không làm đơn nào trong chuyến giao sau `h_o`.
5. Nếu số chuyến nhiều hơn số shipper có mặt, giữ các chuyến có tổng phạt `P(s_o, p_o)` lớn nhất, đơn của các chuyến còn lại dời sang đợt sau.
6. Mỗi chuyến giao cho một shipper; thứ tự giao được xếp lại bằng cùng bước 3 (TSP, OR-Tools) như mọi phương án khác, rồi tính giờ giao bằng bước 5.

Có thể dùng chiến lược khởi tạo `SAVINGS` có sẵn trong OR-Tools, kèm ràng buộc sức chứa, thời lượng và hạn giao (VRPTW).

### 6.6. Ngoại lệ

| Tình huống | Cách xử lý | Trạng thái |
|---|---|---|
| Đơn thiếu `p_o` (mô hình lỗi, thiếu đặc trưng) | Dùng tỷ lệ trễ lịch sử của AOI thay cho `p_o`, bật cờ | `OK`, kèm cờ |
| Đơn thiếu tọa độ | Dùng tâm AOI của đơn, bật cờ; nếu AOI cũng thiếu thì loại và ghi nhật ký | `THIEU_TOA_DO` |
| Đơn thuộc AOI mới, chưa có trong bản đồ khu | Gán vào khu có tâm gần nhất, bật cờ để lần lập vùng sau xử lý | `NGOAI_KHU` |
| Tổng nhu cầu vượt năng lực khu | Giao đơn gấp trước, phần còn lại dời đợt; báo quản lý trạm | `THIEU_NANG_LUC` |
| Bộ giải MIP hoặc TSP quá thời gian | Dùng phương án tham lam đã tính sẵn | `PHUONG_AN_DU_PHONG` |
| Bài toán A không cân bằng được với `β` | Nới `β` từng bước 0,05, ghi lại giá trị dùng | `OK`, kèm cảnh báo |
| `K < Z` | Từ chối, yêu cầu giảm `Z` | `THIEU_NANG_LUC` |

### 6.7. Mã giả

```
HÀM phan_vung(aoi, Z, K, beta):
    NẾU K < Z: TRẢ VỀ {trang_thai: THIEU_NANG_LUC}
    loại AOI thiếu tọa độ, ghi THIEU_TOA_DO
    tam ← kmeans_trong_so(aoi, Z)
    LẶP đến khi gán không đổi HOẶC đủ số vòng:
        gan ← gan_can_bang_tai(aoi, tam, beta)          # MIP
        NẾU không khả thi: beta ← beta + 0.05, ghi cảnh báo, TIẾP TỤC
        tam ← tam_trong_so(aoi, gan)
    ty_le ← tai_moi_khu(gan) / tong_tai
    ghi_nhat_ky(gan, ty_le, chi_so_phan_vung(gan))
    TRẢ VỀ {trang_thai: OK, gan, tam, ty_le}


HÀM dieu_phoi_dot(khu, w, don_moi, don_ton, shipper):
    don ← don_moi ∪ don_ton
    điền tọa độ thiếu bằng tâm AOI (THIEU_TOA_DO); AOI lạ → khu gần nhất (NGOAI_KHU)
    VỚI MỖI đơn o thiếu p_o: o.p ← ty_le_tre_lich_su(o.aoi), bật cờ
    VỚI MỖI đơn o:
        o.phat ← M NẾU o.han_giao < bat_dau(w + 1), NGƯỢC LẠI o.p / o.do_gap
    sắp don theo (phat giảm dần, so_lan_bi_doi giảm dần)
    chon ← phần đầu của don vừa |shipper| × Q;  doi ← phần còn lại
    NẾU doi khác rỗng: trang_thai ← THIEU_NANG_LUC

    cum ← gan_co_suc_chua(chon, shipper, Q)             # MIP hoặc tham lam
    VỚI MỖI shipper k:
        THỬ:      lo_trinh[k] ← tsp_ortools(tram, cum[k], gioi_han_thoi_gian)
        NẾU LỖI:  lo_trinh[k] ← lang_gieng_gan_nhat_2opt(tram, cum[k])
                  trang_thai ← PHUONG_AN_DU_PHONG
        TRONG KHI thoi_luong(lo_trinh[k]) > H_w:
            bỏ đơn có do_gap lớn nhất khỏi lo_trinh[k], thêm vào doi
            tính lại lo_trinh[k]

    VỚI MỖI đơn o đã xếp: o.gio_giao ← tinh_gio_giao(lo_trinh, bat_dau(w) + t_cho(tram, w), v, t_dv)
                          o.tre ← (o.gio_giao > o.han_giao)
    VỚI MỖI đơn o trong doi: o.so_lan_bi_doi += 1
    luu_don_ton(khu, w + 1, doi)
    ghi_nhat_ky(khu, w, lo_trinh, doi, chi_so)
    TRẢ VỀ {trang_thai, phuong_an: lo_trinh, don_doi_dot: doi, chi_so}


HÀM chay_lai(tap_ngay, phuong_an_A, phuong_an_B):
    vung ← phuong_an_A(nhu_cau_train)
    VỚI MỖI ngày D trong tap_ngay:
        NẾU đầu tháng HOẶC tải lệch > gamma trong 7 ngày: vung ← phuong_an_A(nhu_cau_gan_nhat)
        shipper_D ← shipper thật có mặt ngày D, chia cho các khu theo vung.ty_le
        VỚI MỖI đợt w, MỖI khu: phuong_an_B(khu, w, ...)
    TRẢ VỀ tổng hợp chỉ số
```

---

## 7. Đánh giá

### 7.1. Chỉ số

| Loại | Chỉ số | Công thức, ý nghĩa | Chiều tốt |
|---|---|---|---|
| Vận hành (chính) | **Tỷ lệ đơn trễ** | Số đơn giao sau hạn / tổng đơn | Thấp hơn |
| Vận hành | Tổng giờ trễ | Tổng `(giờ giao − h_o)` của các đơn trễ | Thấp hơn |
| Vận hành | Số đơn tồn cuối ngày | Đơn chưa giao khi hết đợt cuối | Thấp hơn |
| Chi phí | Tổng km, km mỗi đơn | Quãng đường của toàn đội | Thấp hơn |
| Cân bằng | Hệ số biến thiên tải | Giữa các khu (A), giữa các shipper (B) | Thấp hơn |
| Năng lực | Mức sử dụng thời lượng đợt | Giờ làm / `H_w` | Gần 1 nhưng không vượt |
| Phân vùng | Độ gọn | Khoảng cách trung bình có trọng số từ đơn tới tâm khu | Thấp hơn |
| Ổn định | Mức xáo trộn khi lập lại | Tỷ lệ AOI đổi khu (A), tỷ lệ đơn đổi shipper (B) | Thấp hơn |
| Kỹ thuật | Thời gian giải | Giây cho mỗi lần chạy A và mỗi đợt của B | Thấp hơn |
| Kỹ thuật | Sai số bộ đánh giá | MAE (phút) giữa giờ giao tính lại và giờ giao thật của cách làm thật | Thấp hơn |
| Dự báo | PR-AUC, Recall, Brier score | Chất lượng `p_o` so với đối chứng theo AOI, trên tập test | PR-AUC cao hơn, Brier thấp hơn |
| Dự báo → vận hành | Tỷ lệ trễ giảm thêm nhờ `p_o` | Chênh lệch giữa B có và không có `p_o`, so với mức trần | Cao hơn |

### 7.2. Kịch bản thực nghiệm (trên tập test)

| Kịch bản | Điều kiện | Kiểm chứng |
|---|---|---|
| KB1. Vận hành bình thường | Toàn bộ đơn và shipper thật của tập test | So sánh đề xuất với cách làm thật và các đối chứng, trên mọi chỉ số |
| KB2. Cao điểm | Các ngày có lượng đơn thật cao nhất (10% ngày đông nhất); thêm trường hợp bớt 20% và 40% shipper | Phương án có giữ tỷ lệ trễ thấp khi năng lực căng không |
| KB3. Biến động | 10% và 20% shipper nghỉ giữa ngày, chọn ngẫu nhiên trong số shipper thật | Lập lại phương án trong ngày, đo tỷ lệ trễ và mức xáo trộn |
| KB4. Năng lực | Thay số shipper từ thấp đến cao | Đường cong tỷ lệ trễ theo số shipper: cần bao nhiêu shipper để đạt mục tiêu |
| KB5. Ngoại lệ | Đơn thiếu tọa độ, AOI mới, `K < Z`, giới hạn thời gian giải rất nhỏ | Trả đúng trạng thái ngoại lệ, không dừng hệ thống |
| KB6. Khái quát | Chạy lại toàn bộ trên các trạm của Hàng Châu, giữ nguyên cấu hình | Kết luận có giữ ở thành phố khác không |

KB3 chọn ngẫu nhiên nên chạy 5 seed, báo cáo trung bình và độ lệch chuẩn. Mọi phương án dùng cùng seed và cùng dữ liệu.

---

## 8. Câu hỏi nghiên cứu

| RQ | Câu hỏi |
|---|---|
| RQ1 | Phân vùng cân bằng tải giảm độ lệch tải và tỷ lệ trễ bao nhiêu so với khu giao thật của Cainiao? |
| RQ2 | Phân cụm có sức chứa và ưu tiên độ gấp giảm tỷ lệ trễ bao nhiêu so với cách chia đơn thật? Phải đánh đổi bao nhiêu km? |
| RQ3 | Cần bao nhiêu shipper để giữ tỷ lệ trễ dưới mục tiêu? Phương án đề xuất tiết kiệm được bao nhiêu shipper so với cách làm thật ở cùng tỷ lệ trễ? |
| RQ4 | Khi cao điểm hoặc shipper nghỉ giữa ngày, lập lại phương án giữ chất lượng ra sao và gây xáo trộn bao nhiêu? |
| RQ5 | Dự báo nguy cơ trễ tốt hơn đối chứng theo AOI bao nhiêu, và khi đưa vào điều phối thì giảm thêm bao nhiêu đơn trễ so với chỉ dùng hạn giao? |

---

## 9. Điểm mới so với các nghiên cứu trước

| Nghiên cứu trước | Hạn chế | Đề tài bổ sung |
|---|---|---|
| Các bài toán chuẩn đi kèm LaDe (Wu et al., 2023): dự đoán lộ trình, dự đoán thời gian giao, dự báo số đơn | Dự đoán hành vi của cách làm hiện tại, không đề xuất cách điều phối mới | Dùng LaDe để **ra quyết định** phân vùng và chia đơn, đo tác động lên tỷ lệ trễ |
| Salari, Liu & Shen (2022), *M&SOM* | Dự báo thời gian giao để hứa với khách, không gắn với điều phối chặng cuối | Đưa xác suất trễ vào quyết định chia đơn và đo giá trị vận hành của dự báo |
| Bài toán phân vùng (districting) kinh điển | Thường tách rời khỏi việc chia đơn hằng ngày, đánh giá trên dữ liệu giả lập | Phân vùng (A) và chia đơn (B) đánh giá chung, đối chứng với **khu giao và cách chia đơn thật** |
| Cluster-first, route-second (Fisher & Jaikumar, 1981) | Mục tiêu chính là quãng đường | Đưa độ gấp theo hạn giao vào bước phân cụm để giảm giao trễ |
| Bộ dữ liệu Amazon Last Mile (Merchán et al., 2024) | Mỗi tuyến chỉ một tài xế, không có bài toán chia đơn cho nhiều shipper | Chia đơn cho nhiều shipper trong cùng khu, với shipper có mặt thật mỗi ngày |

*Nhóm (LT1, L1) kiểm tra lại các nghiên cứu đã dùng LaDe trước khi khẳng định điểm mới.*

---

## 10. Giả định và giới hạn

- **Hạn giao là quy tắc nghiệp vụ**, không có trong dữ liệu (mục 4.3); nhóm phân tích độ nhạy theo quy tắc và có phương án dự phòng bằng LaDe-P.
- **Kết quả của cách điều phối mới được tính lại** bằng mô hình thời gian di chuyển ước lượng từ dữ liệu, không quan sát được ngoài thực tế. Sai số của mô hình được đo bằng cách tính lại cách làm thật và so với kết quả thật (mục 6.5).
- **Khoảng chờ trước khi xuất phát** (mục 4.4) là đặc điểm vận hành của trạm mà dữ liệu không giải thích được (có thể shipper đi lấy hàng hoặc làm việc khác ở trạm). Đề tài giữ nguyên khoảng chờ như thực tế cho mọi phương án và **không** tính phần giảm trễ nhờ rút ngắn khoảng chờ. Phần đơn trễ do khoảng chờ nằm ngoài tầm của điều phối; báo cáo tách riêng phần này khi phân tích kết quả.
- Tọa độ trong LaDe đã được **làm nhiễu** để bảo mật (độ chính xác khoảng 10 m); đủ cho phân vùng theo AOI và ước lượng quãng đường.
- LaDe-D **không có cân nặng, kích thước** kiện hàng, nên sức chứa chỉ tính theo số đơn.
- Shipper Cainiao thường **vừa giao vừa lấy hàng**; LaDe-D chỉ có phần giao. Thời gian lấy hàng nằm ẩn trong khoảng cách giữa các lần giao thật, nên đã được tính gộp vào `t_dv`, `v` và `t_cho` ước lượng. Không ghép được đơn lấy hàng từ LaDe-P vì mã shipper hai phần không khớp (mục 4.3).
- Giả thuyết **mỗi `region_id` là vùng phục vụ của một trạm** được kiểm tra trên dữ liệu (mục 4.1); nếu không đúng, nhóm định nghĩa trạm theo cụm vị trí `accept_gps`.
- Bối cảnh là Trung Quốc; kết luận ghi rõ phạm vi (các trạm được chọn ở Thượng Hải, kiểm tra thêm ở Hàng Châu).
- Dữ liệu dùng theo giấy phép phi thương mại.

---

## 11. Sản phẩm đầu ra

1. Tiểu luận 4 chương theo khung của thầy.
2. Mã nguồn có điểm vào `main.py`, chạy lại được toàn bộ theo README.
3. Bộ chạy lại theo từng đợt, chạy được cả phương án đề xuất, cách làm thật và đối chứng.
4. Mô hình dự báo nguy cơ trễ, đã hiệu chỉnh xác suất.
5. Bộ ca kiểm thử và kết quả.
6. Web demo:
   - Bản đồ trạm với khu đề xuất và khu thật của Cainiao, tải và số shipper mỗi khu.
   - Chọn một ngày, một đợt, một khu: xem đơn cần giao (tô màu theo nguy cơ trễ), cách chia cho từng shipper, lộ trình trên bản đồ, đơn bị dời và lý do; đặt cạnh lộ trình thật của shipper.
   - Trình diễn một biến động (shipper nghỉ) và một ngoại lệ, kèm trạng thái hệ thống trả về.
7. Slide thuyết trình.

---

## 12. Phân công tóm tắt

**Thành viên nhóm**

| STT | Mã | Họ tên | Ngành |
|---|---|---|---|
| 1 | **TN** (nhóm trưởng) | Nguyễn Hoàng Anh | Smart Logistics |
| 2 | **W1** | Nguyễn Quách Nguyên Khang | Smart Logistics |
| 3 | **W2** | Nguyễn Quang Trung Kiên | Smart Logistics |
| 4 | **LT1** | Huỳnh Nguyễn Mỹ Huyền | Công nghệ thông tin (Smart Logistics) |
| 5 | **LT2** | Đỗ Hữu Huân | Smart Logistics |
| 6 | **LT3** | Đinh Hồ Thống Nhất | Smart Logistics |
| 7 | **L1** | Châu Trung Hiếu | Logistics và quản lý chuỗi cung ứng |
| 8 | **L2** | Huỳnh Phạm Thảo Ngọc | Logistics và quản lý chuỗi cung ứng |

MSSV và email: xem file `Thanh_vien_nhom.md` ở thư mục gốc (chỉ lưu trên máy, không đẩy lên GitHub).

**Vai trò**

| Thành viên | Phụ trách chính |
|---|---|
| TN (nhóm trưởng, IT) | Dữ liệu LaDe, hạn giao, ước lượng tham số vận hành; mô hình dự báo; bộ chạy lại và bộ đánh giá; bài toán A, B và toàn bộ thực nghiệm (RQ1–RQ5) |
| W1, W2 (IT) | Web demo bản đồ khu và lộ trình; khung chạy lại, `main.py`, xử lý ngoại lệ, tích hợp, kiểm thử, README |
| LT1, LT2, LT3 (IT) | Cơ sở lý thuyết (phân vùng; phân cụm và bài toán gán có ràng buộc; TSP, OR-Tools; dự báo và hiệu chỉnh xác suất; đánh giá phản thực tế, chỉ số), đặc tả, mã giả, hình minh họa |
| L1 (Logistics) | Nghiệp vụ trạm giao hàng chặng cuối (mô hình trạm, AOI, shipper), quy trình AS-IS, sơ đồ AS-IS và TO-BE, tổng quan tài liệu, ghép báo cáo |
| L2 (Logistics) | Mục tiêu và chỉ số; căn cứ cho quy tắc hạn giao; đối chiếu tham số ước lượng với tài liệu; phân tích kết quả; slide |

Chi tiết phân công và tiến độ: xem [Phan_cong_nhom.md](Phan_cong_nhom.md).

---

## 13. Tài liệu tham khảo

- Wu, L., Wen, H., Hu, H., et al. (2023). LaDe: The First Comprehensive Last-mile Delivery Dataset from Industry. arXiv:2306.10675. Dữ liệu: https://huggingface.co/datasets/Cainiao-AI/LaDe
- Clarke, G., & Wright, J. W. (1964). Scheduling of vehicles from a central depot to a number of delivery points. *Operations Research*, 12(4), 568–581.
- Fisher, M. L., & Jaikumar, R. (1981). A generalized assignment heuristic for vehicle routing. *Networks*, 11(2), 109–124.
- Kalcsics, J., & Ríos-Mercado, R. Z. (2019). Districting Problems. In G. Laporte, S. Nickel, & F. Saldanha da Gama (Eds.), *Location Science* (2nd ed.). Springer.
- Merchán, D., Arora, J., Pachon, J., Konduri, K., Winkenbach, M., Parks, S., & Noszek, J. (2024). 2021 Amazon Last Mile Routing Research Challenge: Data Set. *Transportation Science*, 58(1).
- Salari, N., Liu, S., & Shen, Z.-J. M. (2022). Real-Time Delivery Time Forecasting and Promising in Online Retailing: When Will Your Package Arrive? *Manufacturing & Service Operations Management*, 24(3), 1421–1436.
- Google OR-Tools. https://developers.google.com/optimization

*Nhóm kiểm tra lại thông tin trích dẫn (tác giả, tập, số, trang; nơi công bố chính thức của LaDe) trước khi đưa vào báo cáo.*
