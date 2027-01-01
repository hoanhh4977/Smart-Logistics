# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.5, 01/01/2027, người yêu cầu: TN).
# [AI] Prompt: "Viết module dự báo nguy cơ trễ theo mục 6.4 đặc tả: hàm tạo đặc trưng chỉ dùng thông tin có tại
#              accept_time (không dùng đặc trưng shipper), kiểm định chéo theo thời gian TimeSeriesSplit K=5 không
#              xáo trộn, ba mô hình (nền tảng AOI, hồi quy logistic, LightGBM có trọng số lớp), hiệu chỉnh xác suất
#              Isotonic/Platt trên val, chỉ số PR-AUC, Brier; lưu và đọc bảng p_o theo order_id."
"""Dự báo nguy cơ trễ p_o của từng đơn tại thời điểm nhận (mục 3.3, 6.4 của đặc tả).

Nguyên tắc chống rò rỉ:
- Đặc trưng "trong ngày" chỉ đếm các đơn có t_nhan / t_giao trước t_nhan của đơn đang xét.
- Đặc trưng "lịch sử" (tỷ lệ trễ của AOI, khu, trạm) chỉ dùng các ngày trước ngày của đơn.
- Không dùng courier_id, delivery_time hay bất kỳ cột nào sinh ra sau lúc nhận.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

GIO_KET_THUC = 21.0
LAM_MIN = 20.0  # độ mạnh làm mượt tỷ lệ trễ AOI về tỷ lệ của khu (số đơn "giả")

SO = ["km_tram", "gio", "gio_con_lai", "thu", "don_den_nay_tram", "don_den_nay_khu", "ton_tram", "ton_khu",
      "K_D", "don_moi_shipper", "tre_aoi_lich_su", "so_don_aoi_lich_su", "tre_khu_lich_su", "tre_tram_7ngay"]
LOAI = ["khu_goc", "aoi_type"]
DAC_TRUNG = SO + LOAI


def km(lat1, lng1, lat2, lng2):
    lat1, lng1, lat2, lng2 = map(np.radians, (lat1, lng1, lat2, lng2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lng2 - lng1) / 2) ** 2
    return 2 * 6371 * np.arcsin(np.sqrt(a))


def _dem_truoc(d: pd.DataFrame, nhom: list[str]) -> tuple[pd.Series, pd.Series]:
    """Trong mỗi nhóm (ngày, ...): số đơn đã nhận trước t_nhan và số đơn đã giao trước t_nhan."""
    nhan = pd.Series(0, index=d.index, dtype=float)
    giao = pd.Series(0, index=d.index, dtype=float)
    for _, g in d.groupby(nhom, sort=False):
        tn = g["t_nhan"].values
        nhan[g.index] = np.searchsorted(np.sort(tn), tn, side="left")
        giao[g.index] = np.searchsorted(np.sort(g["t_giao"].values), tn, side="left")
    return nhan, giao


def _ty_le_ngay_truoc(d: pd.DataFrame, khoa: str) -> tuple[pd.Series, pd.Series]:
    """Tổng đơn và tổng đơn trễ của `khoa` trong các ngày TRƯỚC ngày của mỗi đơn (cộng dồn)."""
    ngay = d.groupby([khoa, "ngay"])["tre"].agg(["size", "sum"]).reset_index().sort_values([khoa, "ngay"])
    g = ngay.groupby(khoa)
    ngay["n_truoc"] = g["size"].cumsum() - ngay["size"]
    ngay["t_truoc"] = g["sum"].cumsum() - ngay["sum"]
    m = d[[khoa, "ngay"]].merge(ngay[[khoa, "ngay", "n_truoc", "t_truoc"]], on=[khoa, "ngay"], how="left")
    return pd.Series(m["n_truoc"].values, index=d.index), pd.Series(m["t_truoc"].values, index=d.index)


def tao_dac_trung(don: pd.DataFrame, shipper_ngay: pd.DataFrame, hub_lat: float, hub_lng: float) -> pd.DataFrame:
    """Trả bảng đặc trưng (cùng index với don) cho mọi đơn; chỉ dùng thông tin có tại accept_time."""
    d = don.copy()
    X = pd.DataFrame(index=d.index)
    X["km_tram"] = km(d["lat"], d["lng"], hub_lat, hub_lng)
    X["gio"] = (d["t_nhan"] - d["t_nhan"].dt.normalize()).dt.total_seconds() / 3600
    X["gio_con_lai"] = GIO_KET_THUC - X["gio"]
    X["thu"] = d["ngay"].dt.dayofweek

    nhan, giao = _dem_truoc(d, ["ngay"])
    X["don_den_nay_tram"], X["ton_tram"] = nhan, nhan - giao
    nhan, giao = _dem_truoc(d, ["ngay", "khu_goc"])
    X["don_den_nay_khu"], X["ton_khu"] = nhan, nhan - giao

    # Số shipper đi làm trong ngày: biết từ đầu ca (điểm danh sáng)
    kd = shipper_ngay.assign(ngay=pd.to_datetime(shipper_ngay["ngay"])).set_index("ngay")["K_D"]
    X["K_D"] = d["ngay"].map(kd).astype(float)
    X["don_moi_shipper"] = X["don_den_nay_tram"] / X["K_D"]

    # Lịch sử các ngày trước: khu_goc, rồi AOI làm mượt về tỷ lệ của khu
    n_k, t_k = _ty_le_ngay_truoc(d, "khu_goc")
    nen = d["tre"][d["ngay"] == d["ngay"].min()].mean()  # tỷ lệ ngày đầu làm tiên nghiệm khi chưa có lịch sử
    X["tre_khu_lich_su"] = ((t_k + LAM_MIN * nen) / (n_k + LAM_MIN)).astype(float)
    n_a, t_a = _ty_le_ngay_truoc(d, "aoi_id")
    X["so_don_aoi_lich_su"] = n_a.astype(float)
    X["tre_aoi_lich_su"] = ((t_a + LAM_MIN * X["tre_khu_lich_su"]) / (n_a + LAM_MIN)).astype(float)

    # Tỷ lệ trễ cả trạm trong 7 ngày trước (không gồm hôm nay)
    theo_ngay = d.groupby("ngay")["tre"].agg(["size", "sum"]).sort_index()
    cuon = theo_ngay.rolling(7, min_periods=1).sum().shift(1)
    tl7 = (cuon["sum"] / cuon["size"]).fillna(nen)
    X["tre_tram_7ngay"] = d["ngay"].map(tl7).astype(float)

    X["khu_goc"] = d["khu_goc"].astype(str)
    X["aoi_type"] = d["aoi_type"].astype(str)
    return X[DAC_TRUNG]


def chi_so(y, p) -> dict:
    y, p = np.asarray(y), np.asarray(p)
    return dict(PR_AUC=average_precision_score(y, p), ROC_AUC=roc_auc_score(y, p), Brier=brier_score_loss(y, p),
                ty_le_tre=y.mean(), p_tb=p.mean())


# ---------- Mô hình ----------

def mo_hinh_lr(C: float = 1.0, can_bang: bool = True):
    tien_xu_ly = ColumnTransformer([("so", StandardScaler(), SO),
                                    ("loai", OneHotEncoder(handle_unknown="ignore"), LOAI)])
    return make_pipeline(tien_xu_ly, LogisticRegression(C=C, max_iter=2000,
                                                        class_weight="balanced" if can_bang else None))


def _lgb_X(X: pd.DataFrame) -> pd.DataFrame:
    X = X.copy()
    for c in LOAI:
        X[c] = X[c].astype("category")
    return X


class MoHinhLGBM:
    """Bọc LightGBM để dùng chung giao diện fit / predict_proba với sklearn (cột loại thành category)."""

    def __init__(self, **tham_so):
        import lightgbm as lgb
        mac_dinh = dict(n_estimators=400, learning_rate=0.03, num_leaves=31, min_child_samples=50,
                        subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0, verbose=-1,
                        random_state=42)
        mac_dinh.update(tham_so)
        self.tham_so = mac_dinh
        self.m = lgb.LGBMClassifier(**mac_dinh)

    def fit(self, X, y):
        self.m.fit(_lgb_X(X), y)
        return self

    def predict_proba(self, X):
        return self.m.predict_proba(_lgb_X(X))


class NenTangAOI:
    """Mô hình nền tảng: p_o = tỷ lệ trễ lịch sử (làm mượt) của AOI."""

    def fit(self, X, y):
        return self

    def predict_proba(self, X):
        p = X["tre_aoi_lich_su"].clip(0, 1).values
        return np.c_[1 - p, p]


def cv_thoi_gian(tao_mo_hinh, X: pd.DataFrame, y: pd.Series, K: int = 5) -> pd.DataFrame:
    """TimeSeriesSplit K lát theo thứ tự t_nhan (X, y đã sắp theo thời gian), không xáo trộn."""
    hang = []
    for i, (tr, te) in enumerate(TimeSeriesSplit(n_splits=K).split(X)):
        m = tao_mo_hinh().fit(X.iloc[tr], y.iloc[tr])
        hang.append(dict(lat=i + 1, n_train=len(tr), n_test=len(te), **chi_so(y.iloc[te], m.predict_proba(X.iloc[te])[:, 1])))
    return pd.DataFrame(hang)


class HieuChinh:
    """Hiệu chỉnh xác suất đã học trên val: 'isotonic', 'platt' hoặc 'khong' (giữ nguyên p)."""

    def __init__(self, cach: str = "isotonic"):
        self.cach = cach

    def fit(self, p, y):
        p = np.asarray(p)
        if self.cach == "khong":
            return self
        if self.cach == "isotonic":
            self.m = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(p, y)
        else:
            self.m = LogisticRegression().fit(_logit(p)[:, None], y)
        return self

    def __call__(self, p):
        p = np.asarray(p)
        if self.cach == "khong":
            return p
        if self.cach == "isotonic":
            return self.m.predict(p)
        return self.m.predict_proba(_logit(p)[:, None])[:, 1]


def _logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


# ---------- Đọc bảng p_o đã tính (dùng trong interfaces.du_bao) ----------

DUONG_DAN_P = "data/processed/nguy_co_tre.parquet"


def doc_nguy_co(duong_dan: str = DUONG_DAN_P) -> pd.Series:
    t = pd.read_parquet(duong_dan)
    return t.set_index("order_id")["p_o"]
