# 3.3. Các hàm cốt lõi

*Người viết: TN. Phần khung chạy lại theo đợt và xử lý ngoại lệ do W2 bổ sung khi ghép Chương 3.*

Chương trình có bốn hàm cốt lõi, khai báo trong `src/interfaces.py`, với tên, tham số và khóa trả về thống nhất với W2 từ ngày 17/12. Mỗi hàm chỉ là lớp vỏ mỏng. Phần tính toán nằm trong các module riêng:

| Hàm (`src/interfaces.py`) | Việc | Module cài đặt | Notebook minh hoạ |
|---|---|---|---|
| `phan_vung(aoi, Z, K, beta)` | Bài toán A: chia AOI thành `Z` khu cân bằng tải, chia shipper cho từng khu | `src/zoning.py` | 06 |
| `du_bao(don)` | Trả nguy cơ trễ `p_o` của từng đơn tại lúc nhận | `src/forecast.py` | 08 |
| `chia_don(khu, dot, don, shipper, tham_so)` | Bài toán B: chia đơn của một khu trong một đợt cho các shipper đang ở trạm | `src/dispatch.py` | 09 |
| `tinh_gio_giao(lo_trinh, bat_dau, toa_do, tham_so)` | Bộ đánh giá: tính giờ giao từng đơn theo một lộ trình | `src/interfaces.py`, `src/replay.py` | 09 |

Ngoài ra, `src/replay.py` chứa bộ chạy lại từng ngày, từng đợt (dùng ba hàm trên), và `src/osm.py` chứa bản đồ đường OSM với Dijkstra và A*.

Mọi kết quả trả về là một `dict` có khóa `trang_thai` thuộc `OK`, `THIEU_TOA_DO`, `NGOAI_KHU`, `THIEU_NANG_LUC`, `PHUONG_AN_DU_PHONG` (mục 6.6 của đặc tả).

## 3.3.1. `phan_vung`: phân vùng AOI và phân bổ shipper (bài toán A)

**Đầu vào:** bảng AOI của trạm (`aoi_id`, `lat`, `lng`, `nhu_cau_ngay` = số đơn trung bình mỗi ngày trên train), số khu `Z`, số shipper `K`, độ lệch tải cho phép `β`.

**Các bước:**
1. Nếu `K < Z` thì trả `THIEU_NANG_LUC`. AOI thiếu toạ độ bị loại, ghi cảnh báo `THIEU_TOA_DO`.
2. Đổi toạ độ sang mặt phẳng (km). Khởi tạo `Z` tâm bằng K-means có trọng số theo nhu cầu.
3. Lặp, cho đến khi phép gán không đổi:
   - **Gán cân bằng tải bằng MIP** (HiGHS qua `scipy.optimize.milp`). Cực tiểu tổng khoảng cách có trọng số từ AOI tới tâm khu, với ràng buộc mỗi AOI thuộc đúng một khu (không tách AOI) và tải mỗi khu nằm trong `[(1−β)·D/Z, (1+β)·D/Z]`. Nếu không khả thi thì nới `β` thêm 0,05 và ghi cảnh báo.
   - Cập nhật tâm khu theo trọng số.
4. **Chia shipper:** vét cạn mọi cách chia `K` shipper cho `Z` khu, mỗi khu ít nhất một người. Số cách là `C(K−1, Z−1)` (công thức chia kẹo Euler, với K = 13, Z = 2 là 12 cách). Chọn cách có tải lớn nhất trên mỗi shipper nhỏ nhất; hoà thì chọn cách gần tỷ lệ tải nhất (`src/zoning.py: phan_bo_vet_can`). Khi số cách vượt 10^6 thì dùng phần dư lớn nhất (`phan_bo_phan_du_lon_nhat`), hàm này cũng là phương án so sánh.

**Đầu ra:** `gan` (AOI → khu), `tam`, `ty_le_shipper`, chỉ số `do_lech_tai_CV` và độ gọn. Kết quả chạy ở notebook 06: chọn `Z` = 2, `β` = 0,15. CV tải giữa các shipper trong ngày giảm từ mức của cách làm hiện tại xuống 0,047.

## 3.3.2. `du_bao`: dự báo nguy cơ trễ

**Nhãn:** `tre = 1` khi `delivery_time > accept_time + 4 giờ`. **Thời điểm dự báo:** lúc nhận đơn.

**Đặc trưng** (16 cột, `src/forecast.py: tao_dac_trung`). Chỉ dùng thông tin có tại thời điểm nhận đơn. Không dùng mã shipper, vì lúc đó chưa biết ai sẽ giao.

| Nhóm | Đặc trưng |
|---|---|
| Vị trí | khoảng cách chim bay tới trạm, `khu_goc`, loại AOI |
| Thời gian | giờ nhận, số giờ còn lại đến 21:00, thứ trong tuần |
| Tải trong ngày | số đơn đã nhận từ đầu ngày (cả trạm, cùng khu); số đơn đã nhận mà chưa giao (tồn) |
| Năng lực | số shipper đi làm hôm đó; số đơn đã nhận chia cho số shipper |
| Lịch sử | tỷ lệ trễ các ngày trước của AOI (làm mượt về tỷ lệ của khu), của khu, của trạm trong 7 ngày gần nhất; số đơn lịch sử của AOI |

Để **chống rò rỉ**, đặc trưng "trong ngày" chỉ đếm các đơn nhận hoặc giao trước thời điểm nhận của đơn đang xét, và đặc trưng "lịch sử" chỉ dùng các ngày trước.

**Mô hình** (notebook 08):
- **Nền tảng:** `p_o` bằng tỷ lệ trễ lịch sử của AOI.
- **Hồi quy logistic:** chuẩn hoá biến số, mã hoá one-hot biến loại, trọng số lớp cân bằng.
- **LightGBM:** siêu tham số chọn bằng Optuna (40 lượt, TPE), cực đại trung bình PR-AUC của kiểm định chéo theo thời gian `TimeSeriesSplit` K = 5 trên train (không xáo trộn). Có dùng trọng số lớp hay không cũng do Optuna chọn.
- **Hiệu chỉnh xác suất:** chọn riêng cho từng mô hình giữa Isotonic, Platt và không hiệu chỉnh. Chia val theo thời gian làm hai nửa, học trên nửa đầu, so Brier trên nửa sau.

**Kết quả trên test (chạy một lần):**

| Mô hình | PR-AUC | ROC-AUC | Brier | Đơn trễ nằm trong 20% `p_o` cao nhất |
|---|---|---|---|---|
| Nền tảng AOI | 0,401 | 0,644 | 0,178 | 34,0% |
| Hồi quy logistic | 0,433 | 0,674 | 0,174 | 36,3% |
| **LightGBM** | **0,515** | **0,716** | **0,165** | **41,2%** |

Tỷ lệ trễ của test là 25,2%, nên đoán ngẫu nhiên cho PR-AUC khoảng 0,25. LightGBM giữ nguyên xác suất (không hiệu chỉnh), vì tỷ lệ trễ trong val tăng theo thời gian (nửa đầu 18,2%, nửa sau 27,3%) và hiệu chỉnh học trên nửa đầu làm Brier của nửa sau kém đi.

**Hàm `du_bao(don)`** đọc bảng `p_o` đã tính cho mọi đơn (`nguy_co_tre.parquet`). Với tập train, bảng dùng dự báo ngoài lát của kiểm định chéo, để không dùng dự báo trên chính dữ liệu đã học. Đơn không có trong bảng nhận `NaN`. Khi đó `chia_don` thay bằng tỷ lệ trễ lịch sử và bật cờ (mục 6.6).

## 3.3.3. `chia_don`: chia đơn trong một đợt (bài toán B)

**Đầu vào:** đơn cần giao của khu (gồm đơn tồn), với toạ độ, hạn giao `h_o`, `p_o`, số lần đã bị dời; danh sách shipper đang ở trạm; tham số `Q`, `H`, `v`, `t_dv`, giờ bắt đầu đợt này `t_w` và đợt sau `t_{w+1}`, `t_cho`, `λ`.

**Các bước** (`src/dispatch.py: chia_mot_dot`):

0. **Gộp điểm dừng.** Đơn cùng toạ độ (làm tròn 4 chữ số) thành một điểm dừng. Phạt của điểm dừng bằng tổng phạt các đơn.
1. **Phạt và chọn điểm dừng.** Độ gấp `s_o = h_o − t_w` (giờ). Phạt `P = M` nếu `h_o < t_{w+1}` (dời là chắc chắn trễ), ngược lại `P = p_o / s_o`. Thứ tự ưu tiên:
   - đầu tiên là nhóm M còn cứu được (`s_o ≥ 0`);
   - tiếp theo là nhóm M đã quá hạn;
   - còn lại theo phạt giảm dần, rồi theo số lần bị dời.

   Chỉ lấy phần đầu danh sách vừa `(số shipper ở trạm) × Q` đơn. Phần còn lại dời đợt và trạng thái là `THIEU_NANG_LUC`.
2. **Số shipper `k_w`.** Thử `k` từ cận dưới `max(⌈Σ đơn / Q⌉, ⌈số điểm · t_dv / H⌉)` đến số shipper ở trạm. Giữ `k` có giá trị mục tiêu nhỏ nhất:
   > *số đơn trễ + số đơn nhóm M bị dời + λ · tổng km*

   Dừng khi tăng `k` hai lần liền mà không giảm giá trị mục tiêu.
3. **Phân cụm và xây chuyến.**
   - Phân cụm **GMM** (hiệp phương sai đầy đủ, khởi tạo k-means++, trọng số theo số đơn bằng cách lặp điểm). Chi phí gán điểm `i` vào cụm `j` là `−log` mật độ của thành phần `j` tại `i`.
   - Chèn lần lượt từng điểm dừng theo thứ tự ưu tiên ở bước 1 vào **vị trí làm tăng km ít nhất** của chuyến thuộc cụm có chi phí thấp nhất ("cụm nhà").
   - Một vị trí chỉ hợp lệ khi không vượt `Q`, không vượt `H`, và không làm đơn nào đang kịp hạn bị trễ. Điểm không thuộc nhóm M còn phải tự kịp hạn.
   - Nếu cụm nhà không có vị trí hợp lệ thì thử các cụm khác theo chi phí tăng dần. Nếu vẫn không được thì điểm đó dời đợt.
4. **Xếp thứ tự giao:** giải TSP cho mỗi chuyến bằng OR-Tools (`PATH_CHEAPEST_ARC` + tìm kiếm cục bộ, giới hạn 1 giây). Nếu thứ tự lúc xây chuyến cho ít đơn trễ hơn thì giữ thứ tự đó. OR-Tools lỗi hoặc hết giờ thì dùng láng giềng gần nhất + 2-opt và trả `PHUONG_AN_DU_PHONG`.
5. **Kiểm tra thời lượng:** nếu `T_k > H`, bỏ dần điểm có độ gấp lớn nhất sang danh sách dời.
6. **Tính giờ giao** bằng bộ đánh giá (mục 3.3.4).

**Các phương án đối chứng** dùng chung hàm, khác tham số `phuong_an`:

| `phuong_an` | Khác với đề xuất ở đâu |
|---|---|
| `kmeans` | Bước 3 phân cụm bằng K-means có trọng số, chi phí gán là bình phương khoảng cách tới tâm |
| `khong_do_gap` | Chọn đơn theo thứ tự về trạm. Gán có sức chứa thuần tuý (MIP), chỉ kiểm tra `Q`, `H` |
| `xoay_vong` | Chia đơn theo thứ tự về trạm, lần lượt cho từng shipper, không xét vị trí và độ gấp |
| `clarke_wright` | Bước 2–3 thay bằng thuật toán tiết kiệm Clarke–Wright: ghép hai chuyến khi không vượt `Q`, `H` và không làm đơn kịp hạn bị trễ; thừa chuyến thì giữ các chuyến có tổng phạt lớn nhất |
| `de_xuat`, cột p = hằng số | Không dùng dự báo: `p_o` thay bằng tỷ lệ trễ trung bình của train |
| `de_xuat`, cột p = nhãn thật | Mức trần: `p_o` thay bằng nhãn trễ thật |

Mọi phương án dùng chung bước 4–6, để chênh lệch chỉ đến từ cách chọn và chia đơn.

**Đầu ra** (định dạng mục 5.2 của đặc tả): `phuong_an` (mỗi shipper một danh sách đơn theo thứ tự giao, km, giờ làm, số đơn), `don_doi_dot` (đơn dời kèm độ gấp và lý do), `chi_so` (số đơn trễ, tổng km, CV tải), `trang_thai`, `canh_bao`.

## 3.3.4. `tinh_gio_giao`: bộ đánh giá

Cho một lộ trình (danh sách đơn theo thứ tự giao) và giờ xuất phát `bat_dau = t_w + t_cho(w)`:

> giờ giao của điểm dừng thứ `m` = `bat_dau` + Σ (km chặng · ρ · 60 / v + t_dv) của `m` chặng đầu.

Mọi đơn cùng một điểm dừng có cùng giờ giao, và `t_dv` chỉ tính một lần cho mỗi điểm dừng. Mặc định khoảng cách là đường chim bay với `ρ = 1`, vì `v` ước lượng trên đường chim bay đã gộp độ vòng của đường. Có thể thay bằng khoảng cách đường thật trên bản đồ OSM (`src/osm.py: KhoangCachDuong`).

**Kiểm định bộ đánh giá** (làm trên val, trước mọi so sánh; `src/replay.py: tinh_lai_thuc_te`): giữ nguyên cách chia đơn và thứ tự giao thật, tính lại giờ giao rồi so với `delivery_time` thật. Kết quả ở notebook 09 (mục 1): tỷ lệ trễ tính lại 16,4% so với 22,7% thật, nhãn trễ/đúng hạn khớp ở 87,2% số đơn, sai số tuyệt đối trung vị của giờ giao 24 phút. MAE 141 phút, chủ yếu do 9,4% đơn thật giao sang ngày sau; bỏ các đơn này thì MAE còn 33,5 phút. Như vậy bộ đánh giá đánh giá thấp tỷ lệ trễ khoảng 6 điểm %. Vì mọi phương án đều được đánh giá bằng cùng bộ đánh giá này, phép so sánh công bằng là giữa các phương án mô phỏng và **cách làm thật được tính lại** (đối chứng 2), không phải giữa phương án mô phỏng và số liệu thật.

## 3.3.5. Bộ chạy lại và bản đồ (tóm tắt)

- **`chay_lai`** (`src/replay.py`): với mỗi ngày của tập val hoặc test, chia shipper có mặt cho các khu bằng cùng cách vét cạn ở bước 4 của mục 3.3.1. Ở mỗi đợt, lấy đơn mới về trạm cộng đơn tồn, rồi gọi `chia_mot_dot` cho từng khu với các shipper **đã quay về trạm**. Đơn bị dời sang đợt sau, đơn tồn cuối ngày sang ngày sau. Hàm hỗ trợ giảm số shipper (KB2, KB4) và shipper nghỉ giữa ngày (KB3). `tong_hop` tính các chỉ số của mục 7.1.
- **Bản đồ OSM** (`src/osm.py`, notebook 11):
  - Tải mạng đường vùng phục vụ bằng `osmnx`, gắn đơn vào nút gần nhất.
  - Tự cài **Dijkstra** và **A*** (heuristic là khoảng cách chim bay) có đếm số nút phải xét. Tính ma trận khoảng cách đường thật bằng Dijkstra nhiều nguồn, có lưu đệm.
  - Đo hệ số đường vòng `ρ`.
  - Dựng lộ trình theo đường phố (chuỗi nút OSM) cho web demo.
