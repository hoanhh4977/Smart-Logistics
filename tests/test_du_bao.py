# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.6, 02/01/2027, người yêu cầu: TN).
# [AI] Prompt: "Viết ca kiểm thử cho phần dự báo (src/forecast.py, interfaces.du_bao) để đưa vào mục 3.5: đặc trưng không dùng
#              thông tin sau lúc nhận đơn, số đơn đã nhận và đang tồn khớp cách đếm tay, tỷ lệ trễ lịch sử chỉ tính các ngày
#              trước, K-fold theo thời gian không xáo trộn, thiếu p_o thì trả NaN, và giới hạn ở ngày đầu tiên. Dữ liệu tự tạo."
"""Ca kiểm thử dự báo nguy cơ trễ: chống rò rỉ dữ liệu, chia fold theo thời gian, thiếu dự báo (mục 6.4, 6.6 của đặc tả)."""
import numpy as np
import pandas as pd
import pytest

import src.forecast as fc
from src.interfaces import du_bao

HUB = (10.8078, 106.6591)


def bang_don(ds):
    """ds: (ngày trong tháng 6, giờ nhận, giờ giao, khu, AOI, trễ 0/1). Giờ là số thập phân, trên 24 là sang ngày sau."""
    n = pd.to_datetime([f"2026-06-{x[0]:02d}" for x in ds])
    return pd.DataFrame(dict(order_id=range(len(ds)), courier_id="S1", lat=10.81, lng=106.66, ngay=n,
                             t_nhan=n + pd.to_timedelta([x[1] for x in ds], unit="h"),
                             t_giao=n + pd.to_timedelta([x[2] for x in ds], unit="h"),
                             khu_goc=[x[3] for x in ds], aoi_id=[x[4] for x in ds], aoi_type=1, tre=[x[5] for x in ds]))


def dac_trung(don):
    shipper_ngay = pd.DataFrame(dict(ngay=sorted(don["ngay"].unique()), K_D=4))
    return fc.tao_dac_trung(don, shipper_ngay, *HUB)


def don_ngau_nhien(so_ngay=5, moi_ngay=40, seed=0):
    rng = np.random.default_rng(seed)
    return bang_don([(n + 1, nhan, nhan + rng.uniform(0.3, 8), f"R{rng.integers(1, 4)}", f"A{rng.integers(1, 9)}",
                      int(rng.random() < 0.25)) for n in range(so_ngay) for nhan in np.sort(rng.uniform(7, 20, moi_ngay))])


def test_D01_dac_trung_khong_dung_thong_tin_tuong_lai():
    """Bỏ mọi đơn nhận sau 12:00 ngày 4, đổi giờ giao và nhãn của các đơn chưa giao lúc đó, đổi cả shipper: đặc trưng của các
    đơn nhận trước 12:00 ngày 4 phải giữ nguyên."""
    don = don_ngau_nhien()
    T = pd.Timestamp("2026-06-04 12:00")
    truoc = don["t_nhan"] <= T
    sua = don[truoc].copy()
    chua_giao = (sua["t_giao"] > T) & (sua["ngay"] == T.normalize())
    sua.loc[chua_giao, "t_giao"] += pd.Timedelta(hours=5)
    sua.loc[chua_giao, "tre"] = 1 - sua.loc[chua_giao, "tre"]
    sua["courier_id"] = "S9"
    pd.testing.assert_frame_equal(dac_trung(don)[truoc], dac_trung(sua))
    print(f"Thực tế: {int(truoc.sum())} đơn × {len(fc.DAC_TRUNG)} đặc trưng không đổi, sau khi bỏ {int((~truoc).sum())} đơn và "
          f"sửa {int(chua_giao.sum())} đơn")
    assert chua_giao.sum() > 0


def test_D02_so_don_da_nhan_va_dang_ton():
    """Lúc nhận đơn cuối (10:00): trạm đã nhận 3, đã giao 2 nên tồn 1; khu R1 đã nhận 2, đã giao 1 nên tồn 1; 4 shipper."""
    x = dac_trung(bang_don([(1, 8, 8.5, "R1", "A1", 0), (1, 9, 12, "R1", "A1", 0), (1, 9.5, 9.8, "R2", "A2", 0),
                            (1, 10, 11, "R1", "A1", 0)])).iloc[3]
    cot = ["don_den_nay_tram", "ton_tram", "don_den_nay_khu", "ton_khu", "don_moi_shipper"]
    print("Thực tế:", x[cot].to_dict())
    assert x[cot].tolist() == [3, 1, 2, 1, 0.75]


def test_D03_ty_le_tre_lich_su_chi_tinh_ngay_truoc():
    """Ngày 1 trễ 4/10, ngày 2 trễ 1/10. Ngày 3 phải thấy 5/20 dù chính ngày 3 trễ cả 10 đơn; làm mượt với 20 đơn giả."""
    don = bang_don([(n, 8 + k / 10, 9 + k / 10, "R1", "A1", int(k < so_tre)) for n, so_tre in [(1, 4), (2, 1), (3, 10)]
                    for k in range(10)])
    x = dac_trung(don).iloc[-1]
    khu = (5 + 20 * 0.4) / (20 + 20)            # 0,4 là tỷ lệ trễ ngày đầu, dùng làm giá trị khởi đầu
    aoi = (5 + 20 * khu) / (20 + 20)
    print("Thực tế:", {c: round(float(x[c]), 4) for c in ["tre_khu_lich_su", "tre_aoi_lich_su", "tre_tram_7ngay"]})
    assert x["tre_khu_lich_su"] == pytest.approx(khu) and x["tre_aoi_lich_su"] == pytest.approx(aoi)
    assert x["tre_tram_7ngay"] == pytest.approx(5 / 20) and x["so_don_aoi_lich_su"] == 20


def test_D04_k_fold_theo_thoi_gian_khong_xao_tron():
    """Mỗi lát: mọi đơn huấn luyện đứng trước mọi đơn kiểm tra; phần huấn luyện dài dần; 5 lát kiểm tra không chồng nhau."""
    lat = []

    class MoHinhGhiLai:
        def fit(self, X, y):
            self.cuoi_train = X.index.max()
            return self

        def predict_proba(self, X):
            lat.append((self.cuoi_train, X.index.min(), X.index.max()))
            return np.c_[np.full(len(X), 0.5), np.full(len(X), 0.5)]

    X = pd.DataFrame(dict(x=range(120)))
    bang = fc.cv_thoi_gian(MoHinhGhiLai, X, pd.Series([0, 1] * 60), K=5)
    print("Thực tế: (đơn train cuối, đơn kiểm tra đầu, đơn kiểm tra cuối) =", lat)
    assert len(bang) == 5 and bang["n_train"].is_monotonic_increasing
    assert all(train < dau <= cuoi for train, dau, cuoi in lat)
    assert all(a[2] < b[1] for a, b in zip(lat[:-1], lat[1:]))


def test_D05_thieu_du_bao_thi_tra_nan(monkeypatch):
    """Đơn không có trong bảng p_o: trả NaN đúng vị trí. Chưa có file bảng p_o: mọi đơn NaN, chương trình không dừng."""
    don = pd.DataFrame(dict(order_id=[11, 12, 13]))
    monkeypatch.setattr(fc, "doc_nguy_co", lambda *_: pd.Series({11: 0.3, 13: 0.7}))
    p = du_bao(don)
    assert p.index.tolist() == [11, 12, 13]
    assert p[11] == 0.3 and np.isnan(p[12]) and p[13] == 0.7

    def chua_co_file(*_):
        raise FileNotFoundError

    monkeypatch.setattr(fc, "doc_nguy_co", chua_co_file)
    print("Thực tế:", p.tolist(), "; chưa có file:", du_bao(don).tolist())
    assert du_bao(don).isna().all()


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="Giới hạn: ngày đầu của dữ liệu lấy tỷ lệ trễ của chính ngày đó làm giá trị khởi đầu")
def test_D06_gioi_han_ngay_dau_tien():
    """Đổi nhãn các đơn buổi chiều ngày đầu: đặc trưng của đơn buổi sáng cùng ngày đáng ra phải giữ nguyên."""
    don = don_ngau_nhien(so_ngay=1)
    chieu = don["t_nhan"].dt.hour >= 12
    sua = don.assign(tre=don["tre"].where(~chieu, 1 - don["tre"]))
    a, b = (dac_trung(d)[~chieu] for d in (don, sua))
    print("Thực tế: đặc trưng bị đổi:", [c for c in a if not a[c].equals(b[c])])
    pd.testing.assert_frame_equal(a, b)
