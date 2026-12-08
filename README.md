# Smart Logistics: Cảnh báo sớm nguy cơ giao hàng trễ hạn theo giai đoạn đơn hàng

Đề tài: *Xây dựng mô hình trí tuệ nhân tạo cảnh báo sớm nguy cơ giao hàng trễ hạn theo giai đoạn đơn hàng trong logistics thương mại điện tử: trường hợp Olist.*

Hệ thống dự báo xác suất một đơn hàng bị giao trễ tại 3 mốc:

| Mốc | Thời điểm | Thông tin có thêm |
|---|---|---|
| T0 | Khách đặt đơn | Đơn hàng, sản phẩm, địa lý, ngày hẹn, lịch sử người bán |
| T1 | Đơn được duyệt | Thời gian duyệt |
| T2 | Người bán giao cho đơn vị vận chuyển | Thời gian người bán xử lý, có giao trễ so với hạn không |

Khi nguy cơ vượt ngưỡng, hệ thống tạo cảnh báo (xanh, vàng, đỏ), kèm lý do và gợi ý can thiệp.

---

## Cấu trúc thư mục

```
smart-logistics/
├── main.py                     # IT4  Điểm vào chương trình
├── requirements.txt
├── data/
│   ├── raw/                    #      Dữ liệu gốc Olist (tự tải, không đẩy lên git)
│   ├── processed/              # IT6  Dữ liệu sạch, đã chia train / val / test
│   └── features/               # IT2  Đặc trưng theo mốc T0, T1, T2
├── src/
│   ├── config.py               # IT6  Đường dẫn, mốc chia thời gian, seed
│   ├── data.py                 # IT6  Đọc, làm sạch, chia dữ liệu
│   ├── features.py             # IT2  Tạo đặc trưng theo mốc, kiểm tra rò rỉ
│   ├── evaluation.py           # IT3  Hàm đánh giá chung, lưu dự đoán
│   ├── explain.py              # IT2  SHAP, lý do cảnh báo từng đơn
│   ├── alert.py                # IT5  Hiệu chỉnh, ngưỡng, quy tắc cảnh báo
│   ├── replay.py               # IT1  Phát lại sự kiện, kịch bản đánh giá
│   └── models/
│       ├── rule_baseline.py        # IT1  Quy tắc theo tuyến (đối chứng)
│       ├── logistic_model.py       # IT1  Logistic Regression
│       ├── stacking_model.py       # IT1  Stacking
│       ├── lightgbm_model.py       # IT2  LightGBM
│       ├── random_forest_model.py  # IT3  Random Forest
│       ├── xgboost_model.py        # IT3  XGBoost
│       ├── automl_model.py         # IT3  AutoML (mức trần)
│       ├── catboost_model.py       # IT5  CatBoost
│       ├── catboost_chi_phi_model.py # IT5  CatBoost học có chi phí
│       ├── survival_model.py       # IT6  Phân tích sống sót
│       └── ebm_model.py            # IT6  EBM
├── app/
│   └── streamlit_app.py        # IT4  Web demo
├── tests/                      #      Mỗi người viết ca kiểm thử cho phần mình
├── notebooks/                  #      Notebook thử nghiệm cá nhân (đặt tên: <ma>_<noi_dung>.ipynb)
├── models/                     #      Mô hình đã train (không đẩy lên git)
├── outputs/
│   ├── predictions/            #      Xác suất dự đoán của từng mô hình
│   ├── results/                #      Bảng chỉ số, biểu đồ
│   └── logs/                   #      Nhật ký cảnh báo
└── docs/
    └── ca_kiem_thu.md          # IT4  Bảng ca kiểm thử (mục 3.5)
```

---

## Cài đặt

Yêu cầu Python 3.10 trở lên.

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS, Linux
source .venv/bin/activate

pip install -r requirements.txt
```

## Chuẩn bị dữ liệu

1. Tải bộ **Brazilian E-Commerce Public Dataset by Olist** trên Kaggle.
2. Giải nén 9 file CSV vào `data/raw/`.
3. Chạy làm sạch (IT6):

```bash
python main.py clean
```

Dữ liệu gốc thuộc Olist, phát hành trên Kaggle. Không đẩy dữ liệu lên git.

## Chạy chương trình

```bash
python main.py clean                       # IT6: làm sạch, chia train / val / test
python main.py features                    # IT2: tạo đặc trưng T0, T1, T2
python main.py train --model lightgbm      # Train một mô hình trên cả 3 mốc
python main.py train --model all           # Train tất cả mô hình
python main.py evaluate                    # So sánh mọi mô hình trên tập test
python main.py replay --kich-ban KB1       # Chạy kịch bản đánh giá
streamlit run app/streamlit_app.py         # Mở web demo
```

Tên mô hình hợp lệ: xem `MODELS` trong [src/models/__init__.py](src/models/__init__.py).

## Chạy kiểm thử

```bash
pytest
```

---

## Quy ước chung

### Giao diện mô hình
Mỗi file trong `src/models/` phải có:

```python
NAME = "ten_mo_hinh"

def train(X_train, y_train, X_val=None, y_val=None):
    ...
    return model

def predict_proba(model, X):
    ...
    return xac_suat  # mảng 1 chiều, giá trị trong [0, 1], cùng thứ tự với X
```

### Dữ liệu
- **Chỉ IT6 làm sạch và sửa dữ liệu.** Thấy lỗi thì báo IT6.
- Đặc trưng do IT2 xuất ra. Mỗi đặc trưng phải ghi rõ biết được tại mốc nào.
- Tập test **chỉ dùng cho đánh giá cuối**. Chọn tham số và ngưỡng trên tập val.

### Lưu dự đoán
Dùng `evaluation.save_predictions(...)`. File `outputs/predictions/<ten_mo_hinh>.csv` có các cột: `order_id`, `split`, `moc`, `xac_suat`.

### Git
- Mỗi người làm trên nhánh riêng, đặt tên theo mã: `it1-doi-chung`, `it2-dac-trung`, ...
- Mở pull request vào `main`. **IT6 duyệt** trước khi gộp.
- Không đẩy lên git: dữ liệu, mô hình đã train, file `.env`.
- Commit nhỏ, thông điệp rõ: `IT2: thêm đặc trưng khoảng cách Haversine`.

### Bàn giao
Đẩy lên repo, nhắn nhóm chat: đã xong gì, nằm ở đâu, lưu ý gì. Người nhận trả lời "đã nhận" trong ngày.
