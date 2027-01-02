# Smart Logistics: Phân vùng và điều phối shipper chặng cuối kết hợp dự báo nguy cơ giao trễ

Đề tài: *Phân vùng và điều phối shipper chặng cuối kết hợp dự báo nguy cơ giao trễ trong thương mại điện tử*, dữ liệu giao hàng thật quận Tân Bình, TP.HCM (**`vn_lastmile_tanbinh`**, Giao Hàng Nhanh, 1 trạm Tân Bình, 8 khu R01–R08, hạn giao 4 giờ).

| Thành phần | Làm gì | Tần suất |
|---|---|---|
| **Bài toán A** | Chia vùng phục vụ của trạm thành các khu cân bằng tải (K-means có trọng số + MIP), phân số shipper cho từng khu (vét cạn, đếm bằng công thức chia kẹo Euler) | Theo tháng |
| **Dự báo** | Ước lượng xác suất trễ `p_o` của mỗi đơn ngay khi trạm nhận đơn (LightGBM/CatBoost, K-fold theo thời gian) | Mỗi đơn |
| **Bài toán B** | Mỗi đợt giao: gộp đơn trùng toạ độ GPS thành điểm dừng, xếp ưu tiên (đơn gấp, đơn nguy cơ cao), ghép chuyến bằng thuật toán tiết kiệm Clarke–Wright (số chuyến = số shipper cần điều), xếp thứ tự giao (TSP, OR-Tools) theo khoảng cách đường thật trên bản đồ OSM (Dijkstra/A*) | Mỗi đợt giao |

Đối chứng là cách làm hiện tại ghi trong dữ liệu (khu giao, cách chia đơn).

**Tài liệu** (thư mục [Thông tin đề tài/](<Thông tin đề tài/>)):
- [Đặc tả bài toán](<Thông tin đề tài/De_tai_Smart_Logistics.md>)
- [Phân công nhóm](<Thông tin đề tài/Phan_cong_nhom.md>)
- [Từ điển dữ liệu](<Thông tin đề tài/Tu_dien_du_lieu.md>)
- [Deadline từng ngày](<Thông tin đề tài/Deadline.md>) · [File theo dõi Excel](<Thông tin đề tài/Theo_doi_deadline.xlsx>)
- [Sườn slide Chương 1](<Thông tin đề tài/Suon_slide_Chuong1.md>)
- [Yêu cầu của thầy](<Thông tin đề tài/Yeu_cau_cua_thay.md>)

---

## Cài đặt

Chạy từ thư mục chứa `main.py` của bản đã tích hợp W2. Dùng Python 3.11 trở lên cho các ví dụ dưới đây. Nếu đã kích hoạt môi trường của dự án, chuyển thẳng đến bước cài thư viện.

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS và Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Cài thư viện và kiểm tra điểm vào**

```bash
python -m pip install -r requirements.txt
python -m pip install osmnx networkx
python -X utf8 main.py --help
```

`requirements.txt` có `scikit-learn` cho GMM và K-means. Cài thêm `osmnx` và `networkx` để đọc đồ thị đường và kiểm thử OSM. Có thể chạy kiểm thử với dữ liệu tự tạo trước khi nhận dữ liệu riêng.

## Chuẩn bị dữ liệu Tân Bình

TN chuẩn bị bộ `vn_lastmile_tanbinh` từ `data/vn_lastmile_tanbinh/vn_lastmile_tanbinh/orders_delivery.csv` theo các notebook 02 → 03 → 06 → 07 → 08 → 09. W1 và W2 nhận các tệp đã xử lý qua kênh riêng. Đặt trực tiếp sáu tệp sau trong `data/processed/` hoặc truyền thư mục chứa chúng qua `--data`.

| Tệp | Nội dung |
|---|---|
| `don.parquet` | Đơn hàng, tập dữ liệu, khu gốc và hạn giao sau bốn giờ |
| `tham_so.json` | Tọa độ trạm TB và tham số từng khu R01–R08 |
| `tram.csv` | Thông tin trạm để kiểm tra cấu hình |
| `shipper_ngay.csv` | Số shipper có mặt và số đơn từng ngày |
| `khu_de_xuat.csv` | Khu đề xuất của từng AOI |
| `phan_vung.json` | Kết quả phân vùng và phân bổ shipper |

Với `de_xuat` theo lịch trạm, đặt thêm `nguy_co_tre.parquet` (notebook 08) và `tham_so_B.json` (notebook 09) vào cùng thư mục. Khi thiếu dự báo, chương trình dùng lịch sử trễ của AOI rồi đến tỷ lệ của trạm trên tập train. Với tham số B của notebook 09, chương trình đọc H_phut và cấu hình riêng trong so_sanh. Khi thiếu tệp, H mặc định là 360 phút cho đề xuất và 240 phút cho khong_do_gap. Chỉ gmm và kmeans dùng λ, mặc định 0,03. Kiểm tra `co_bang_du_bao`, `co_tham_so_B` và `so_don_dung_lich_su` trong cấu hình trước khi dùng số liệu. Kết quả dùng dữ liệu dự phòng chỉ phục vụ kiểm tra tích hợp.

**Bảo mật dữ liệu.** Giữ dữ liệu, mô hình, bản đồ, bộ nhớ đệm và nhật ký ngoài Git. Không dùng `git add -f` cho các tệp này. Không đăng dữ liệu thật lên PR, issue hoặc trang demo công khai.

## Chạy chương trình

Chương trình dùng một trạm TB. Khi phát triển, luôn ghi rõ `--tap val` (tháng 9). Nếu bỏ tham số này, chương trình dùng `test` (tháng 10), dành cho đánh giá cuối. Ngày trong dữ liệu dùng năm 2000. Khoảng chạy gồm cả hai ngày biên và bắt đầu với tồn bằng 0.

### Đề xuất, đối chứng và shipper nghỉ

Chạy lần lượt ba lệnh sau để so sánh trên cùng hai ngày. Lệnh đầu dùng Clarke–Wright có xét độ gấp và nguy cơ trễ, lệnh thứ hai đọc cách giao thực tế, lệnh thứ ba mô phỏng 10% shipper nghỉ giữa ngày.

```bash
python -X utf8 main.py --lich tram --tap val --phuong-an de_xuat --kich-ban KB1 --tu-ngay 2000-09-01 --den-ngay 2000-09-02
python -X utf8 main.py --lich tram --tap val --phuong-an thuc_te --kich-ban KB1 --tu-ngay 2000-09-01 --den-ngay 2000-09-02
python -X utf8 main.py --lich tram --tap val --phuong-an de_xuat --kich-ban KB3 --nghi 0.1 --seed 0 --tu-ngay 2000-09-01 --den-ngay 2000-09-02
```

| Tùy chọn | Cách dùng |
|---|---|
| `--kich-ban` | Điểm vào W2 chạy KB1 và KB3. KB2, KB4, KB5, KB6 xuất hiện trong trợ giúp nhưng chưa có nhánh chạy tại đây. |
| `--nghi`, `--seed` | KB1 không nghỉ. KB3 nhận 0.1 hoặc 0.2, mặc định 0.1. Giữ cùng seed để so sánh. |
| `--phuong-an` | Lịch trạm hỗ trợ `de_xuat`, `gmm`, `kmeans`, `xoay_vong`, `khong_do_gap`, `khong_p_o`, `muc_tran` và `thuc_te`. Chỉ dùng `muc_tran` làm đối chứng vì có dùng nhãn thật. `thuc_te` chỉ chạy KB1. |
| `--lich` | Mặc định `tram`. Chọn `khu_goc` để tái hiện khung W2 cũ với `de_xuat` (bộ tiết kiệm thử nghiệm trong tiet_kiem.py). Hai lịch có cách tính trễ khác nhau. |
| `--h-phut` | Ghi đè thời lượng tối đa của một chuyến, tính bằng phút và loại trừ thời gian chờ trước xuất phát. |
| `--tsp` | Mặc định `2opt`. Lịch trạm có thêm `ortools`. |

Theo mã nguồn 3c24245, chọn `de_xuat` cho Clarke–Wright có xét độ gấp, `khong_do_gap` cho Clarke–Wright nguyên bản. Tên cũ `clarke_wright` đã bỏ. Để so sánh với phương pháp phân cụm trước rồi chèn, chọn `gmm` hoặc `kmeans`. Không so sánh nhật ký `de_xuat` của phiên bản cũ như thể cùng một thuật toán.

### Chạy với đường bộ OSM

Đặt đồ thị Tân Bình của nhóm tại `data/raw/osm/tanbinh_drive_service.graphml`. Lệnh dưới đây yêu cầu tệp đã có trên máy. Bỏ `--osm` và đường dẫn để chạy đối chứng bằng khoảng cách chim bay. Chỉ dùng OSM cho mô phỏng lịch trạm.

```bash
python -X utf8 main.py --lich tram --tap val --phuong-an de_xuat --kich-ban KB1 --tu-ngay 2000-09-01 --den-ngay 2000-09-01 --osm data/raw/osm/tanbinh_drive_service.graphml
```

### Đọc kết quả và nối với W1

Dòng cuối in đường dẫn trong `outputs/logs/`. Chạy lại cùng tên sẽ ghi đè nhật ký. Với mô phỏng lịch trạm, mở `bao_cao.json` để xem cấu hình, chỉ số tổng hợp và từng đợt. Các tệp `don.jsonl`, `chuyen.jsonl`, `dot.jsonl` và `ngoai_le.jsonl` lần lượt ghi đơn, chuyến, đợt và ngoại lệ. Đối chứng `thuc_te` có hai nhóm chỉ số `gio_thuc_te` và `tinh_lai`.

Sau lệnh KB1 đầu tiên với H = 360, lấy đợt 1, khu 0 ngày 01/09 bằng lệnh sau. Nếu tên thư mục khác, thay bằng đường dẫn vừa in.

```bash
python -X utf8 -c "from src.replay import lay_ket_qua; k=lay_ket_qua('outputs/logs/TB_tram_val_de_xuat_KB1_0pct_seed0_H360_0901-0902','09-01',1,0); print(k['trang_thai'],len(k['phuong_an']),k['chi_so'])"
```

W1 dùng `don_da_giao` để tránh đếm trùng đơn thu hồi trong KB3. Khi vẽ bản đồ, đọc `duong_osm` và kiểm tra `doan_thieu`. Xem [hướng dẫn replay và giao diện W1](docs/W2_replay.md).

## Kiểm thử

```bash
python -X utf8 -m pytest -q -rs
```

Tùy chọn `-rs` liệt kê lý do bỏ qua. Khi thiếu dữ liệu riêng, hai lượt K13 được bỏ qua. K31 dùng đồ thị tự tạo và được bỏ qua nếu thiếu OSMnx. Xem [bảng ca kiểm thử W2](docs/W2_ca_kiem_thu_khung.md).

## Mở demo Streamlit

```bash
python -m streamlit run app/streamlit_app.py
```

Mở địa chỉ Local URL trong terminal. Bản nền `3c24245` mới có trang khung của W1. Có thể kiểm tra kết quả từng đợt bằng `lay_ket_qua` độc lập với giao diện web.

---

## Cấu trúc thư mục

```
Smart-Logistics/
├── main.py                  # W2   Điểm vào chạy toàn bộ
├── requirements.txt
├── Thông tin đề tài/        #      Tài liệu: đặc tả, phân công, deadline
├── data/
│   ├── vn_lastmile_tanbinh/ #      Dữ liệu gốc (tải từ Hugging Face, không đẩy lên git)
│   ├── raw/osm/             # TN   Đồ thị đường OSM quận Tân Bình (.graphml, không đẩy lên git)
│   └── processed/           # TN   Dữ liệu sạch, nhãn trễ, tham số, kết quả (xem Từ điển dữ liệu)
├── src/
│   ├── interfaces.py        # TN, W2  Giao diện 4 hàm cốt lõi: phan_vung, du_bao, chia_don, tinh_gio_giao
│   ├── zoning.py            # TN   Bài toán A: chia khu, phân số shipper cho từng khu
│   ├── forecast.py          # TN   Dự báo nguy cơ trễ p_o: đặc trưng, LR, LightGBM, hiệu chỉnh, K-fold theo thời gian
│   ├── dispatch.py          # TN   Bài toán B: điểm dừng, ưu tiên, Clarke–Wright, TSP; các phương án so sánh
│   ├── replay.py            # TN, W2  Bộ đánh giá, chạy theo đợt, nhật ký và giao diện W1
│   ├── lich_dot.py          # W2   Kiểm tra đầu vào và lập lịch khu gốc
│   ├── ngoai_le.py          # W2   Kiểm tra đơn, xử lý ngoại lệ và ghi nhật ký
│   ├── tiet_kiem.py         # W2   Clarke–Wright của khung khu gốc
│   └── osm.py               # TN   Bản đồ OSM, Dijkstra/A*, khoảng cách theo đường thật
├── app/
│   └── streamlit_app.py     # W1   Web demo bản đồ, mô phỏng shipper trên OSM
├── docs/                    # W2   Hướng dẫn replay và bảng ca kiểm thử
├── tests/                   # W2   Ca kiểm thử (TN gửi ca cho phần thuật toán)
├── notebooks/               # TN   01 EDA, 02 làm sạch, 03 tham số, 04 phân tích trễ, 05 độ nhạy hạn giao,
│                            #      06 bài toán A, 07 điểm dừng, 08 dự báo, 09 bài toán B, 10 kịch bản,
│                            #      11 bản đồ OSM
├── figures/                 # TN   Hình dùng cho báo cáo và slide
└── outputs/                 #      Nhật ký chạy (không đẩy lên git)
```

---

## Quy ước chung

### Giao diện hàm
Bốn hàm cốt lõi khai báo trong [src/interfaces.py](src/interfaces.py): `phan_vung`, `du_bao`, `chia_don`, `tinh_gio_giao`. Sau khi TN và W2 chốt, **không đổi tên, tham số hay khóa trả về** nếu chưa báo cả tổ IT. Mọi kết quả trả về có khóa `trang_thai` thuộc: `OK`, `THIEU_TOA_DO`, `NGOAI_KHU`, `THIEU_NANG_LUC`, `PHUONG_AN_DU_PHONG`.

### Dữ liệu
- **Chỉ TN làm sạch, sửa dữ liệu và chạy thực nghiệm.** Cần số liệu thì nhắn TN.
- **Không đưa dữ liệu lên repo**; dữ liệu do TN gửi riêng (xem mục Dữ liệu).
- Tập test (tháng 10) **chỉ dùng cho đánh giá cuối**. Chọn tham số trên tập validation (tháng 9).
- Ghi rõ mỗi con số là **lấy thẳng từ dữ liệu**, **ước lượng từ dữ liệu**, hay **quy tắc nhóm đặt** (chỉ có hạn giao).

### Dùng AI viết code
Được dùng AI, nhưng **đoạn code nào do AI sinh thì ghi ngay phía trên nó prompt đã dùng**:

```python
# [AI] Prompt: "Viết hàm tính khoảng cách (km) giữa hai toạ độ theo công thức haversine.
#              Tính khoảng cách từ mỗi đơn đến trung vị toạ độ cả thành phố."
def km(lat1, lng1, lat2, lng2):
    ...
```

- Notebook: dòng `# [AI] Prompt:` ở đầu mỗi ô code.
- File `.py`: đầu file ghi công cụ, ngày, người yêu cầu và prompt; hàm nào sinh bằng prompt riêng thì ghi prompt ngay trên hàm đó.
- Code tự viết hoặc đã sửa nhiều thì không cần ghi; sửa một phần thì thêm `# Sửa tay: ...`.
- PR có code AI mà thiếu prompt thì TN không duyệt.

### Git
- Mỗi người làm trên **nhánh riêng**, đặt tên theo mã: `tn-du-lieu`, `w1-demo`, `w2-replay`, ...
- Mở **pull request** vào `main`; **TN duyệt** trước khi gộp. Không đẩy thẳng lên `main`.
- Không đẩy lên git: dữ liệu, mô hình đã train, `outputs/`, file `.env`.
- Commit nhỏ, thông điệp rõ, có mã người làm: `W2: thêm vòng lặp đợt giao`.

### Bàn giao và tiến độ
- Lịch từng ngày và hạn chót của từng người: [Deadline.md](<Thông tin đề tài/Deadline.md>), [Theo_doi_deadline.xlsx](<Thông tin đề tài/Theo_doi_deadline.xlsx>).
- Mỗi tuần 1 chương: **nộp thứ Sáu**, thứ Bảy và Chủ nhật sửa, **báo cáo thầy thứ Hai**.
- Xong việc thì đẩy lên repo và nhắn nhóm chat: đã xong gì, nằm ở đâu, lưu ý gì. Người nhận trả lời "đã nhận" trong ngày.

---

## Thành viên

| Mã | Vai trò |
|---|---|
| **TN** | Nhóm trưởng; dữ liệu, bài toán A và B, dự báo, bộ đánh giá, thực nghiệm |
| **W1** | Web demo bản đồ, mô phỏng shipper trên OSM; định dạng tiểu luận |
| **W2** | Khung chạy lại, ngoại lệ, tích hợp, kiểm thử, README |
| **LT1, LT2, LT3** | Cơ sở lý thuyết, đặc tả, mã giả, hình minh họa |
| **L1, L2** | Hiện trạng, chi phí, chọn giải pháp, quy tắc hạn giao, phân tích kết quả, ghép báo cáo, slide |

Họ tên từng người: xem [Phân công nhóm](<Thông tin đề tài/Phan_cong_nhom.md>).

