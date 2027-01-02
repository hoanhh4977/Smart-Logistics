# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.5, 17/12/2026 tạo khung; 01/01/2027 viết nội dung,
#      người yêu cầu: TN).
# [AI] Prompt: "Viết bộ đánh giá và bộ chạy lại theo từng đợt (mục 6.5, 6.7 của đặc tả): tách chuyến thật từ dữ liệu,
#              ước lượng t_cho theo đợt ở mức trạm, tính lại giờ giao của cách làm thật (t_dv tính một lần mỗi điểm
#              dừng), kiểm định bộ đánh giá trên val; hàm chay_lai mô phỏng từng ngày, từng đợt, từng khu: shipper chỉ
#              được điều khi đã về trạm, đơn dời sang đợt sau, đơn tồn cuối ngày chuyển sang ngày sau; hỗ trợ giảm số
#              shipper (KB4), shipper nghỉ giữa ngày (KB3); hàm tong_hop tính các chỉ số mục 7.1."
"""Bộ đánh giá và bộ chạy lại theo từng đợt (mục 6.5, 6.7 của đặc tả).

Thời gian bên trong bộ chạy lại là số phút kể từ 00:00 của ngày đầu tiên trong giai đoạn chạy.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd

from .dispatch import ThamSoB, chia_mot_dot, km_chim_bay
from .zoning import phan_bo_shipper

NGHI_CHUYEN = 30  # phút: hai lần nhận hàng cách nhau hơn mức này là hai chuyến khác nhau (như notebook 03)


# ---------------------------------------------------------------- các đợt

def hhmm_sang_phut(s: str) -> int:
    h, m = map(int, s.split(":"))
    return 60 * h + m


def tao_dot(bat_dau_goc: list[str], gio_ket_thuc: str = "21:00", buoc_phu: int = 60) -> list[tuple[int, int]]:
    """Đợt gốc đọc từ dữ liệu + đợt phụ mỗi `buoc_phu` phút trong đợt dài hơn `buoc_phu` (để điều lại shipper đã về).
    Trả list (phút bắt đầu, chỉ số đợt gốc 1..W)."""
    goc = [hhmm_sang_phut(s) for s in bat_dau_goc]
    het = hhmm_sang_phut(gio_ket_thuc)
    ra = []
    for w, (a, b) in enumerate(zip(goc, goc[1:] + [het]), start=1):
        t = a
        while t < b:
            ra.append((t, w))
            t += buoc_phu
    return ra


def dot_goc_cua(phut_trong_ngay: np.ndarray, bat_dau_goc: list[str]) -> np.ndarray:
    goc = np.array([hhmm_sang_phut(s) for s in bat_dau_goc])
    return np.clip(np.searchsorted(goc, phut_trong_ngay, side="right"), 1, len(goc))


# ---------------------------------------------------------------- cách làm thật: tách chuyến, t_cho, tính lại

def _phut(t: pd.Series) -> pd.Series:
    return (t - t.dt.normalize()).dt.total_seconds() / 60


def tach_chuyen(d: pd.DataFrame, hub: tuple[float, float]) -> pd.DataFrame:
    """Như notebook 03: chuyến = chuỗi lần nhận hàng cách nhau không quá NGHI_CHUYEN phút của một shipper trong ngày;
    xuất phát = lần nhận muộn nhất; thứ tự giao = thứ tự delivery_time thật. Thêm cột diem (điểm dừng) và moi_diem
    (1 nếu đơn mở một điểm dừng mới so với đơn trước trong chuyến)."""
    d = d.sort_values(["courier_id", "ngay", "t_nhan", "order_id"]).copy()
    cach = d.groupby(["courier_id", "ngay"])["t_nhan"].diff().dt.total_seconds() / 60
    d["chuyen"] = (cach.isna() | (cach > NGHI_CHUYEN)).astype(int).groupby([d["courier_id"], d["ngay"]]).cumsum()
    khoa = ["courier_id", "ngay", "chuyen"]
    d["xuat_phat"] = d.groupby(khoa)["t_nhan"].transform("max")
    d = d.sort_values(khoa + ["t_giao", "order_id"])
    g = d.groupby(khoa)
    d["thu_tu"] = g.cumcount()
    d["diem"] = d["lat"].round(4).astype(str) + "_" + d["lng"].round(4).astype(str)
    d["moi_diem"] = ((d["thu_tu"] == 0) | (g["diem"].shift() != d["diem"])).astype(int)
    d["khoang_cach"] = km_chim_bay(g["lat"].shift(), g["lng"].shift(), d["lat"], d["lng"])
    dau = d["thu_tu"] == 0
    d.loc[dau, "khoang_cach"] = km_chim_bay(hub[0], hub[1], d.loc[dau, "lat"], d.loc[dau, "lng"])
    d["khoang_cach"] = d["khoang_cach"].fillna(0)
    d["phut"] = g["t_giao"].diff().dt.total_seconds() / 60
    d.loc[dau, "phut"] = ((d["t_giao"] - d["xuat_phat"]).dt.total_seconds() / 60)[dau]
    return d


def uoc_luong_t_cho(tr: pd.DataFrame, v: float, t_dv: float, bat_dau_goc: list[str]) -> dict[int, float]:
    """t_cho(trạm, w) = trung vị của (phút chặng đầu − t_dv − km·60/v) của các chuyến xuất phát trong đợt gốc w."""
    dau = tr[(tr["thu_tu"] == 0) & tr["phut"].between(0, 240)]
    du = dau["phut"] - (t_dv + dau["khoang_cach"] * 60 / v)
    w = dot_goc_cua(_phut(dau["xuat_phat"]).values, bat_dau_goc)
    return {int(k): float(x) for k, x in du.groupby(w).median().items()}


def tinh_lai_thuc_te(tr: pd.DataFrame, v: float, t_dv: float, t_cho: dict[int, float], bat_dau_goc: list[str],
                     hub: tuple[float, float]) -> pd.DataFrame:
    """Đối chứng 2: giữ cách chia đơn và thứ tự giao thật, tính lại giờ giao bằng bộ đánh giá.
    Trả tr kèm t_tinh (giờ giao tính lại), tre_tinh, và km_chuyen (km cả chuyến gồm đường về, gán vào đơn đầu)."""
    khoa = ["courier_id", "ngay", "chuyen"]
    w = dot_goc_cua(_phut(tr["xuat_phat"]).values, bat_dau_goc)
    cho = np.where(tr["thu_tu"] == 0, pd.Series(w).map(t_cho).values, 0.0)
    chang = tr["khoang_cach"] * 60 / v + t_dv * tr["moi_diem"] + cho
    cong = chang.groupby([tr[k] for k in khoa]).cumsum()
    r = tr.copy()
    r["t_tinh"] = r["xuat_phat"] + pd.to_timedelta(cong, unit="m")
    r["tre_tinh"] = (r["t_tinh"] > r["han_giao"]).astype(int)
    g = r.groupby(khoa)
    cuoi = g["thu_tu"].transform("max") == r["thu_tu"]
    ve = km_chim_bay(r["lat"], r["lng"], hub[0], hub[1]).where(cuoi, 0)
    r["km_chang"] = r["khoang_cach"] + ve
    return r


def kiem_dinh_bo_danh_gia(r: pd.DataFrame) -> dict:
    sai = (r["t_tinh"] - r["t_giao"]).dt.total_seconds() / 60
    return dict(MAE_phut=float(sai.abs().mean()), sai_so_tuyet_doi_trung_vi=float(sai.abs().median()),
                sai_so_trung_vi=float(sai.median()), tre_that=float(r["tre"].mean()),
                tre_tinh_lai=float(r["tre_tinh"].mean()), chenh_lech_tre=float(r["tre_tinh"].mean() - r["tre"].mean()),
                khop_nhan=float((r["tre_tinh"] == r["tre"]).mean()))


# ---------------------------------------------------------------- bộ chạy lại

@dataclass
class CauHinh:
    ts: ThamSoB
    bat_dau_goc: list[str]
    t_cho: dict[int, float]
    phuong_an: str = "de_xuat"
    cot_p: str = "p_o"
    buoc_phu: int = 60
    gio_ket_thuc: str = "21:00"
    # [AI] Prompt (diễn giải): "Cho W2 thu nhật ký đợt tùy chọn, giữ đầu ra chay_lai của TN."
    nhat_ky_w1: list | None = field(default=None, repr=False, compare=False)


def chay_lai(don: pd.DataFrame, gan_khu: dict, ty_le: dict[int, float], cfg: CauHinh, K: int | None = None,
             seed: int = 0, nghi_giua_ngay: float = 0.0, gio_nghi: str = "12:00", bot_ty_le: float = 0.0) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Chạy lại một giai đoạn (val hoặc test).

    don: order_id, courier_id, aoi_id, lat, lng, t_nhan, han_giao, ngay và cột p (cfg.cot_p).
    gan_khu: aoi_id -> khu (bài toán A). ty_le: khu -> tỷ lệ tải (chia shipper).
    K: nếu có, mỗi ngày chỉ giữ min(K, số shipper thật) shipper, chọn ngẫu nhiên (KB4).
    bot_ty_le: bớt ngẫu nhiên tỷ lệ này số shipper mỗi ngày (KB2).
    nghi_giua_ngay: tỷ lệ shipper nghỉ đột xuất lúc gio_nghi (KB3); đơn họ chưa giao quay về hàng chờ.
    Trả (bảng đơn: order_id, t_giao_sim, shipper, ma_chuyen, khu, so_lan_bi_doi, xao_tron), (nhật ký chuyến).
    """
    rng = np.random.default_rng(seed)
    ngay0 = don["ngay"].min()
    d = don.copy()
    d["khu"] = d["aoi_id"].map(gan_khu).fillna(-1).astype(int)
    d["t_nhan_p"] = (d["t_nhan"] - ngay0).dt.total_seconds() / 60
    d["h"] = (d["han_giao"] - ngay0).dt.total_seconds() / 60
    d["so_lan_bi_doi"] = 0
    cot = ["order_id", "lat", "lng", "t_nhan", "h", "so_lan_bi_doi", cfg.cot_p]
    d = d.rename(columns={"t_nhan": "t_nhan_ts"}).rename(columns={"t_nhan_p": "t_nhan"})
    d = d.sort_values(["t_nhan", "order_id"]).reset_index(drop=True)
    t_nhan_arr = d["t_nhan"].values
    con_tro = 0
    dot = tao_dot(cfg.bat_dau_goc, cfg.gio_ket_thuc, cfg.buoc_phu)
    khu = sorted(ty_le)

    ket_qua, nhat_ky = {}, []
    cho = {z: d.iloc[:0][cot] for z in khu}    # hàng chờ (đơn tồn) theo khu
    so_lan = {}                                 # order_id -> số lần bị dời
    xao_tron = set()
    ngay_ds = sorted(d["ngay"].unique())
    for ngay in ngay_ds:
        goc = (pd.Timestamp(ngay) - ngay0).days * 1440
        hom_nay = d[d["ngay"] == ngay]
        shipper = sorted(hom_nay["courier_id"].astype(str).unique())
        giu = len(shipper)
        if K is not None:
            giu = min(giu, K)
        if bot_ty_le > 0:
            giu = min(giu, int(round(len(shipper) * (1 - bot_ty_le))))
        giu = max(giu, len(ty_le))
        if giu < len(shipper):
            shipper = sorted(rng.choice(shipper, giu, replace=False))
        rng.shuffle(shipper)
        n_z = phan_bo_shipper({z: ty_le[z] for z in khu}, len(shipper))
        ship_khu, i = {}, 0
        for z in khu:
            ship_khu[z] = list(shipper[i:i + n_z[z]]); i += n_z[z]
        nghi = set()
        if nghi_giua_ngay > 0:
            nghi = set(rng.choice(shipper, max(1, int(round(nghi_giua_ngay * len(shipper)))), replace=False))
        t_nghi = goc + hhmm_sang_phut(gio_nghi)
        ranh = {s: goc + dot[0][0] for s in shipper}
        dang_cho_giao = {}  # order_id -> (giờ giao dự kiến, shipper, khu) cho đơn của shipper có thể nghỉ
        da_xu_ly_nghi = False
        for j, (bd, w_goc) in enumerate(dot):
            t_w = goc + bd
            t_sau = goc + dot[j + 1][0] if j + 1 < len(dot) else goc + 1440 + dot[0][0]
            if nghi and not da_xu_ly_nghi and t_w >= t_nghi:
                da_xu_ly_nghi = True
                for o, (g_, s_, z_) in list(dang_cho_giao.items()):
                    if s_ in nghi and g_ > t_nghi:
                        ket_qua.pop(o, None)
                        xao_tron.add(o)
                        cho[z_] = pd.concat([cho[z_], d.loc[d["order_id"] == o, cot]])
                for z in khu:
                    ship_khu[z] = [s for s in ship_khu[z] if s not in nghi]
            het = int(np.searchsorted(t_nhan_arr, t_w, side="right"))
            moi_all = d.iloc[con_tro:het]
            con_tro = het
            for z in khu:
                moi = moi_all[moi_all["khu"] == z][cot]
                hang = pd.concat([cho[z], moi]) if len(moi) else cho[z]
                if not len(hang):
                    continue
                hang = hang.assign(so_lan_bi_doi=hang["order_id"].map(so_lan).fillna(0).astype(int))
                san = [s for s in ship_khu[z] if ranh[s] <= t_w + 1e-9]
                kq = chia_mot_dot(hang, san, t_w, t_sau, t_w + cfg.t_cho[w_goc], cfg.ts, cfg.phuong_an, cfg.cot_p)
                # [AI] Prompt (diễn giải): "Ghi phương án trước khi cập nhật tồn và lịch về trạm."
                if cfg.nhat_ky_w1 is not None:
                    cfg.nhat_ky_w1.append(_ghi_dot_w1(ngay0, ngay, j, z, w_goc, t_w,
                        cfg.t_cho[w_goc], hang, san, kq, len(nhat_ky)))
                dd = kq["dd"]
                for c in kq["chuyen"]:
                    ranh[c.shipper] = c.ve_tram
                    so = 0
                    ma_chuyen = len(nhat_ky)
                    for i_diem, g in zip(c.diem, c.gio):
                        for o in dd["don"].values[i_diem - 1]:
                            ket_qua[o] = (g, c.shipper, z, ma_chuyen)
                            dang_cho_giao[o] = (g, c.shipper, z)
                            so += 1
                    nhat_ky.append(dict(ma_chuyen=ma_chuyen, ngay=ngay, dot=j + 1, dot_goc=w_goc, khu=z, shipper=c.shipper,
                                        so_diem=len(c.diem), so_don=so, km=c.km, gio_lam=(c.ve_tram - t_w - cfg.t_cho[w_goc]) / 60,
                                        trang_thai=kq["trang_thai"], k_w=kq["k_w"], so_san=len(san), giay=kq["giay"]))
                doi = set(kq["doi"])
                for o in doi:
                    so_lan[o] = so_lan.get(o, 0) + 1
                cho[z] = hang[hang["order_id"].isin(doi)][cot]
        for z in khu:  # tồn cuối ngày
            nhat_ky.append(dict(ngay=ngay, dot=0, khu=z, ton_cuoi_ngay=len(cho[z])))
    # Đơn không gán được khu (khu = -1) hoặc còn tồn sau ngày cuối: chưa giao
    ra = d[["order_id", "ngay", "han_giao", "khu"]].copy()
    m = ra["order_id"].map(ket_qua)
    ra["t_giao_sim"] = [ngay0 + pd.Timedelta(minutes=x[0]) if isinstance(x, tuple) else pd.NaT for x in m]
    ra["shipper"] = [x[1] if isinstance(x, tuple) else None for x in m]
    ra["ma_chuyen"] = [x[3] if isinstance(x, tuple) else -1 for x in m]
    ra["so_lan_bi_doi"] = ra["order_id"].map(so_lan).fillna(0).astype(int)
    ra["xao_tron"] = ra["order_id"].isin(xao_tron)
    return ra, pd.DataFrame(nhat_ky)


def tong_hop(ra: pd.DataFrame, nk: pd.DataFrame, H_phut: float) -> dict:
    """Chỉ số mục 7.1. Đơn chưa giao đến hết giai đoạn tính là trễ."""
    giao = ra["t_giao_sim"].notna()
    tre = (~giao) | (ra["t_giao_sim"] > ra["han_giao"])
    gio_tre = ((ra["t_giao_sim"] - ra["han_giao"]).dt.total_seconds() / 3600).clip(lower=0)[giao]
    ch = nk[nk["dot"] > 0]
    ton = nk[nk["dot"] == 0].groupby("ngay")["ton_cuoi_ngay"].sum()
    tai = ch.groupby(["ngay", "shipper"])["so_diem"].sum()
    cv = tai.groupby(level=0).agg(lambda s: s.std(ddof=0) / s.mean() if len(s) > 1 else 0.0)
    so_ngay = ra["ngay"].nunique()
    return dict(ty_le_tre=float(tre.mean()), so_don_tre=int(tre.sum()), tong_gio_tre=float(gio_tre.sum()),
                chua_giao=int((~giao).sum()), ton_cuoi_ngay_tb=float(ton.mean()) if len(ton) else 0.0,
                tong_km=float(ch["km"].sum()), km_moi_don=float(ch["km"].sum() / max(giao.sum(), 1)),
                shipper_moi_dot=float(ch.groupby(["ngay", "dot", "khu"])["shipper"].nunique().mean()),
                shipper_dung_moi_ngay=float(ch.groupby("ngay")["shipper"].nunique().mean()),
                chuyen_moi_ngay=float(len(ch) / so_ngay), don_moi_chuyen=float(ch["so_don"].mean()),
                CV_tai_shipper=float(cv.median()), su_dung_H=float((ch["gio_lam"] * 60 / H_phut).mean()),
                giay_moi_dot=float(ch.groupby(["ngay", "dot", "khu"])["giay"].first().mean()),
                ty_le_du_phong=float((ch["trang_thai"] == "PHUONG_AN_DU_PHONG").mean()),
                xao_tron=float(ra["xao_tron"].mean()))


def tong_hop_thuc_te(r: pd.DataFrame, cot_gio: str) -> dict:
    """Chỉ số của cách làm thật (đối chứng 1: cot_gio='t_giao'; đối chứng 2: cot_gio='t_tinh'), cùng thang với tong_hop.
    r là kết quả tinh_lai_thuc_te (có km_chang, moi_diem, chuyen)."""
    tre = r[cot_gio] > r["han_giao"]
    gio_tre = ((r[cot_gio] - r["han_giao"]).dt.total_seconds() / 3600).clip(lower=0)
    khoa = ["courier_id", "ngay", "chuyen"]
    ch = r.groupby(khoa).agg(so_don=("order_id", "size"))
    tai = r.groupby(["ngay", "courier_id"])["moi_diem"].sum()
    cv = tai.groupby(level=0).agg(lambda s: s.std(ddof=0) / s.mean() if len(s) > 1 else 0.0)
    so_ngay = r["ngay"].nunique()
    return dict(ty_le_tre=float(tre.mean()), so_don_tre=int(tre.sum()), tong_gio_tre=float(gio_tre.sum()),
                chua_giao=0, tong_km=float(r["km_chang"].sum()), km_moi_don=float(r["km_chang"].sum() / len(r)),
                shipper_dung_moi_ngay=float(r.groupby("ngay")["courier_id"].nunique().mean()),
                chuyen_moi_ngay=float(len(ch) / so_ngay), don_moi_chuyen=float(ch["so_don"].mean()),
                CV_tai_shipper=float(cv.median()))


def dot_tram(tr: pd.DataFrame, W: int | None = None) -> list[str]:
    """Giờ bắt đầu các đợt ở mức trạm (cùng cách notebook 03 làm cho từng khu): W = trung vị số chuyến mỗi shipper-ngày;
    đợt 1 = phân vị 5% giờ xuất phát các chuyến, đợt k = phân vị (k−1)/W; làm tròn xuống 15 phút."""
    ch = tr.groupby(["courier_id", "ngay", "chuyen"])["xuat_phat"].first()
    if W is None:
        W = int(ch.groupby(level=[0, 1]).size().median())
    gio = _phut(ch.reset_index()["xuat_phat"]) / 60
    bd = [np.floor(gio.quantile(q) * 4) / 4 for q in [0.05] + [k / W for k in range(1, W)]]
    return [f"{int(h):02d}:{int(round((h % 1) * 60)):02d}" for h in bd]


def nap_du_lieu_B(goc) -> dict:
    """Nạp mọi thứ bài toán B cần: đơn (kèm p_o), tham số v, t_dv, toạ độ trạm, chuyến thật của train, các đợt ở mức
    trạm, Q (phân vị 95 số đơn mỗi chuyến), t_cho theo đợt, bản đồ khu (bài toán A)."""
    import json
    from pathlib import Path
    goc = Path(goc)
    don = pd.read_parquet(goc / "data/processed/don.parquet")
    p = pd.read_parquet(goc / "data/processed/nguy_co_tre.parquet").set_index("order_id")["p_o"]
    don["p_o"] = don["order_id"].map(p)
    don["p_hang"] = float(don.loc[don["tap"] == "train", "tre"].mean())   # không dùng dự báo
    don["p_tran"] = don["tre"].clip(0.02, 0.98)                          # mức trần: nhãn trễ thật
    ts = json.load(open(goc / "data/processed/tham_so.json", encoding="utf-8"))
    hub = (ts["tram"]["TB"]["hub_lat"], ts["tram"]["TB"]["hub_lng"])
    k0 = next(iter(ts["khu_goc"].values()))
    V, TDV = k0["v_kmh"], k0["t_dv_phut"]       # biến thể "chung": mọi khu cùng v, t_dv
    tr = tach_chuyen(don[don["tap"] == "train"], hub)
    dot = dot_tram(tr)
    so_don = tr.groupby(["courier_id", "ngay", "chuyen"]).size()
    Q = int(np.ceil(so_don.quantile(0.95)))
    t_cho = uoc_luong_t_cho(tr, V, TDV, dot)
    khu = pd.read_csv(goc / "data/processed/khu_de_xuat.csv")
    pv = json.load(open(goc / "data/processed/phan_vung.json", encoding="utf-8"))["TB"]
    return dict(don=don, hub=hub, V=V, TDV=TDV, tr=tr, dot=dot, Q=Q, t_cho=t_cho,
                gan=dict(zip(khu["aoi_id"], khu["khu"])), ty_le={int(a): b for a, b in pv["ty_le_shipper"].items()},
                Z=int(pv["Z"]), tam={int(a): tuple(b) for a, b in pv["tam"].items()})


# [AI] ChatGPT, 31/12/2026, người yêu cầu: W2 – Nguyễn Quang Trung Kiên.
# [AI] ChatGPT, 02/01/2027, người yêu cầu: W2 – Nguyễn Quang Trung Kiên.
# [AI] Prompt (diễn giải): "Mô phỏng lịch từng khu, quản lý người rảnh và kiểm tra thời lượng chuyến theo H."
import argparse
import json
import random
from collections import defaultdict, deque
from datetime import date, timedelta
from pathlib import Path

from .interfaces import KetQuaDot
from .lich_dot import DATA, GOC, H_PHUT, doc_du_lieu
from .ngoai_le import chuan_bi_don
from .ngoai_le import khoang_cach_km as haversine
from .tiet_kiem import chia_don


# [AI] Prompt: "Chia danh sách người đi làm theo khu, không dùng lại người đang trên tuyến."
def chia_nguoi(ds, ty_le):
    if len(ds) < len(ty_le):
        raise ValueError("THIEU_NANG_LUC: K < Z, cần giảm số khu")
    so = phan_bo_shipper(ty_le, len(ds))
    ket_qua = {}
    i = 0
    for z, n in so.items():
        ket_qua[z] = ds[i : i + n]
        i += n
    return ket_qua


# [AI] Prompt: "Kiểm tra bảo toàn mã đơn, sức chứa và thời gian trước khi cập nhật tồn."
def kiem_tra(kq, don, nguoi, p):
    da_giao = []
    da_dung = set()
    for t in kq["phuong_an"]:
        if t["shipper"] not in nguoi or t["shipper"] in da_dung:
            raise ValueError("Shipper không khả dụng")
        da_dung.add(t["shipper"])
        if not (
            len(t["don"]) == t["so_don"] <= p["Q"]
            and 0 <= t["gio_lam"] <= p["H"] + 1e-9
            and 0 <= t["km"] < math.inf
        ):
            raise ValueError("Vi phạm giới hạn tuyến")
        da_giao.extend(t["don"])
    doi = [r["order_id"] for r in kq["don_doi_dot"]]
    if sorted(da_giao + doi) != sorted(don):
        raise ValueError("Mất hoặc trùng đơn")
    return da_giao, doi


# [AI] Prompt: "Nhận k_w và danh sách shipper từ bộ giải, kiểm tra số người khả dụng."
def nguoi_dieu(kq, ranh):
    tuyen = [t["shipper"] for t in kq["phuong_an"]]
    ds = list(kq.get("shipper", tuyen))
    k = kq.get("k_w", len(ds))
    if (
        type(k) is not int
        or k != len(ds)
        or len(set(ds)) != k
        or not set(tuyen) <= set(ds) <= set(ranh)
    ):
        raise ValueError("k_w hoặc danh sách shipper không hợp lệ")
    return ds


# [AI] Prompt: "Đối chiếu các phương án k của bộ giải theo cận dưới và số đơn nhóm M bị dời."
def doi_chieu_k(don, ranh, p, ung_vien, nhom_m, lam):
    """Đối chiếu kết quả TN theo k. H và t_dv dùng giờ, lam tính trên km."""
    if not math.isfinite(lam) or lam < 0 or not ranh or don.empty:
        raise ValueError("Cần đơn, shipper và hệ số lambda hợp lệ")
    diem = {(round(a, 4), round(b, 4)) for a, b in zip(don.lat, don.lng)}
    can = max(math.ceil(len(don) / p["Q"]), math.ceil(len(diem) * p["t_dv"] / p["H"]))
    # Khi quá tải, đánh giá phương án dùng toàn bộ người có mặt và dời phần dư.
    tot = None
    ma_m = set(nhom_m)
    for k in range(min(can, len(ranh)), len(ranh) + 1):
        kq = ung_vien(k)
        if kq is None:
            continue
        dieu = nguoi_dieu(kq, ranh)
        if len(dieu) != k:
            raise ValueError("Số shipper không khớp k đang xét")
        giao, doi = kiem_tra(kq, don.order_id, dieu, p)
        tre = kq["chi_so"]["so_don_tre"]
        if not 0 <= tre <= len(giao):
            raise ValueError("Số đơn trễ không hợp lệ")
        diem_so = (
            tre
            + len(ma_m.intersection(doi))
            + lam * sum(t["km"] for t in kq["phuong_an"])
        )
        if tot is None or diem_so < tot[0]:
            tot = (diem_so, k, kq)
    if tot is None:
        raise ValueError("Không có phương án hợp lệ")
    return tot


# [AI] Prompt: "Mô phỏng theo giờ xuất phát từng khu gốc, cập nhật hai khu đề xuất, đơn dời và KB3."
def chay_lai_khung(
    df,
    cfg,
    *,
    seed=0,
    nghi=0.0,
    phuong_an="de_xuat",
    bo_giai=None,
    khoang_cach_km=haversine,
    h_phut=H_PHUT,
):
    """Mỗi lượt có khóa ngày, đợt, khu đề xuất và khu gốc. Giữ tồn xuyên ngày."""
    if not math.isfinite(h_phut) or h_phut <= 0:
        raise ValueError("H phải là số phút dương hữu hạn")
    if nghi not in (0, 0.1, 0.2) or phuong_an not in ("de_xuat", "tiet_kiem"):
        raise ValueError("Khung thử chỉ hỗ trợ de_xuat tạm và tiet_kiem, nghỉ 0/10/20%")
    if df.empty or df.order_id.duplicated().any() or set(df.tram) != {cfg["tram"]}:
        raise ValueError("Sai trạm, trùng hoặc thiếu đơn")
    cot = ["order_id", "aoi_id", "lat", "lng", "khu_goc", "t_nhan", "han_giao"]
    if "nguy_co_tre" in df:
        cot.append("nguy_co_tre")
    hop_le, loai, logs = chuan_bi_don(
        df[cot],
        cfg["gan"],
        cfg["tam"],
        cfg["tam_aoi"],
        cfg["lich_su"],
        tam_tp=cfg["hub"],
        ty_le_tram=cfg["ty_le_tram"],
    )
    tra = df.set_index("order_id")
    for sk in logs:
        ma = sk["order_id"]
        sk.update(
            tram=cfg["tram"],
            ngay=tra.at[ma, "ngay"].strftime("%m-%d"),
            khu_goc=tra.at[ma, "khu_goc"],
            dot=0,
        )
    cho = defaultdict(deque)
    ton = defaultdict(dict)
    ban_den = {}
    giao = set()
    luot = []
    ngay_log = []
    for r in hop_le.sort_values(["t_nhan", "order_id"]).to_dict("records"):
        r["so_lan_bi_doi"] = 0
        cho[r["khu_goc"], int(r["khu"])].append(r)
    for ngay, nhom in df.groupby("ngay", sort=True):
        ten = ngay.strftime("%m-%d")
        ds = sorted(nhom.courier_id.unique().tolist())
        # [AI] Prompt: "KB3 chọn người nghỉ trong K_D của từng ngày."
        k_d = int(cfg["k_theo_ngay"][ngay]) if "k_theo_ngay" in cfg else len(ds)
        if k_d != len(ds):
            raise ValueError("Danh sách shipper không khớp K_D")
        rng = random.Random(f"{seed}/{ten}")
        vang = sorted(rng.sample(ds, math.floor(nghi * k_d + 0.5)))
        phan = chia_nguoi(ds, cfg["ty_le"])
        for s in ds:
            ban_den.setdefault(s, ngay)
        dau_ngay = len(giao)
        for lich in cfg["lich"]:
            goc = lich["goc"]
            dot = lich["dot"]
            di = ngay + timedelta(seconds=lich["di"])
            nghi_dot = vang if di.hour >= 12 else []
            for z in phan:
                ctx = {
                    "tram": cfg["tram"],
                    "ngay": ten,
                    "dot": dot,
                    "khu": z,
                    "khu_goc": goc,
                }
                hang = cho[goc, z]
                don = ton[goc, z]
                cu = len(don)
                while hang and hang[0]["t_nhan"] <= di:
                    r = hang.popleft()
                    don[r["order_id"]] = r
                so_moi = len(don) - cu
                for r in don.values():
                    r["do_gap_gio"] = (r["han_giao"] - di).total_seconds() / 3600
                ranh = [s for s in phan[z] if s not in nghi_dot and ban_den[s] <= di]
                p = dict(
                    lich,
                    **ctx,
                    H=h_phut / 60,
                    H_phut=h_phut,
                    khoang_cach_km=khoang_cach_km,
                    hub=cfg["hub"],
                    tram_lat=cfg["hub"][0],
                    tram_lng=cfg["hub"][1],
                    bat_dau=di,
                    bat_dau_dot_sau=ngay + timedelta(seconds=lich["sau"]),
                    phuong_an=phuong_an,
                    seed=f"{seed}/{ten}/{goc}/{dot}/{z}",
                )
                try:
                    if bo_giai and don and ranh:
                        import pandas as pd

                        kq = bo_giai(
                            z,
                            dot,
                            pd.DataFrame(list(don.values())),
                            ranh.copy(),
                            p.copy(),
                        )
                    else:
                        kq = chia_don(z, dot, list(don.values()), ranh, p)
                except TimeoutError:
                    kq = chia_don(
                        z, dot, list(don.values()), ranh, dict(p, phuong_an="du_phong")
                    )
                    kq["trang_thai"] = "PHUONG_AN_DU_PHONG"
                    logs.append(
                        dict(ctx, trang_thai=kq["trang_thai"], ly_do="QUA_THOI_GIAN")
                    )
                dieu = nguoi_dieu(kq, ranh)
                xong, doi = kiem_tra(kq, don, dieu, p)
                if giao.intersection(xong):
                    raise ValueError("Giao lại đơn cũ")
                giao.update(xong)
                for t in kq["phuong_an"]:
                    ban_den[t["shipper"]] = di + timedelta(hours=t["gio_lam"])
                    t.update(
                        khu_goc=goc,
                        xuat_phat=di.isoformat(),
                        ve_tram=ban_den[t["shipper"]].isoformat(),
                    )
                for ma in xong:
                    del don[ma]
                for r in don.values():
                    r["so_lan_bi_doi"] += 1
                if doi:
                    logs.append(
                        dict(
                            ctx,
                            trang_thai="THIEU_NANG_LUC",
                            ly_do="BAO_QUAN_LY_TRAM",
                            so_don_doi=len(doi),
                        )
                    )
                luot.append(
                    dict(
                        kq,
                        **ctx,
                        gio_xuat_phat=di.strftime("%H:%M:%S"),
                        vuot_khung=lich["vuot"],
                        H=p["H"],
                        H_phut=h_phut,
                        Q=p["Q"],
                        so_moi=so_moi,
                        ton_dau=cu,
                        ton_cuoi=len(doi),
                        so_giao=len(xong),
                        shipper_nghi=nghi_dot,
                        so_shipper=len(ranh),
                        k_w=len(dieu),
                        shipper_dieu=dieu,
                        so_lan_bi_doi={ma: r["so_lan_bi_doi"] for ma, r in don.items()},
                    )
                )
        ngay_log.append(
            {
                "ngay": ten,
                "K_D": k_d,
                "shipper": phan,
                "nghi": vang,
                "da_giao": len(giao) - dau_ngay,
                "ton": sum(map(len, ton.values())),
                "cho": sum(
                    r["t_nhan"] < ngay + timedelta(days=1)
                    for q in cho.values()
                    for r in q
                ),
            }
        )
    con = sorted(ma for q in ton.values() for ma in q)
    chua = sorted(r["order_id"] for q in cho.values() for r in q)
    cach_ly = sorted(loai.order_id)
    if sorted([*con, *chua, *cach_ly, *giao]) != sorted(df.order_id):
        raise ValueError("Không bảo toàn đơn cuối kỳ")
    return {
        "cau_hinh": {
            "tram": cfg["tram"],
            "tap": cfg["tap"],
            "H_phut": h_phut,
            "seed": seed,
            "nghi": nghi,
            "phuong_an": phuong_an,
            "loai": "THU_KHUNG_THEO_KHU_GOC",
            "kiem_chung": cfg.get("kiem_chung", {}),
        },
        "ngay": ngay_log,
        "dot": luot,
        "ngoai_le": logs,
        "ton": con,
        "cho_dot_dau": chua,
        "cach_ly": cach_ly,
        "tong_hop": {
            "dau_vao": len(df),
            "da_giao": len(giao),
            "ton": len(con),
            "chua_den_dot": len(chua),
            "cach_ly": len(cach_ly),
            "so_don_tre": sum(d["chi_so"]["so_don_tre"] for d in luot),
            "tong_km": round(sum(d["chi_so"]["tong_km"] for d in luot), 3),
        },
    }


# [AI] ChatGPT, 02/01/2027, người yêu cầu: W2 – Nguyễn Quang Trung Kiên.
# [AI] Prompt (diễn giải): "Tạo bản ghi W1 cho từng ngày, đợt và khu, kể cả đợt không có đơn."
def _dot_w1(ngay, dot, khu, dot_goc, moc, cho):
    di = moc + pd.Timedelta(minutes=cho)
    return dict(
        tram="TB",
        ngay=pd.Timestamp(ngay).strftime("%m-%d"),
        dot=int(dot),
        khu=int(khu),
        dot_goc=int(dot_goc),
        chot_don=moc.isoformat(),
        xuat_phat=di.isoformat(),
        trang_thai="OK",
        phuong_an=[],
        don_doi_dot=[],
        so_don_cho=0,
        k_w=0,
        chi_so=dict(so_don_tre=0, tong_km=0.0, do_lech_tai_CV=0.0),
    )


# [AI] Prompt (diễn giải): "Chụp kế hoạch tại thời điểm phân công, không thay đổi hàng chờ hoặc bộ giải."
def _ghi_dot_w1(ngay0, ngay, j, z, w, t_w, cho, hang, san, kq, ma_dau):
    goc = pd.Timestamp(ngay0)
    moc = goc + pd.Timedelta(minutes=t_w)
    d = _dot_w1(ngay, j + 1, z, w, moc, cho)
    han = dict(zip(hang.order_id, hang.h))
    dem = dict(zip(hang.order_id, hang.so_lan_bi_doi))
    d.update(
        trang_thai=kq["trang_thai"],
        k_w=int(kq["k_w"]),
        so_san=len(san),
        so_don_cho=len(hang),
    )
    tre = 0
    tai = []
    giao = []
    for n, c in enumerate(kq["chuyen"]):
        ds = []
        gio = {}
        toa = []
        for i, g in zip(c.diem, c.gio):
            r = kq["dd"].iloc[i - 1]
            toa.append([float(r.lat), float(r.lng)])
            for o in r.don:
                ds.append(str(o))
                gio[str(o)] = (goc + pd.Timedelta(minutes=float(g))).isoformat()
                tre += int(g > han[o])
        giao.extend(ds)
        tai.append(len(toa))
        d["phuong_an"].append(
            dict(
                shipper=str(c.shipper),
                ma_chuyen=ma_dau + n,
                don=ds,
                so_don=len(ds),
                km=float(c.km),
                gio_lam=float((c.ve_tram - t_w - cho) / 60),
                so_diem=len(toa),
                diem=toa,
                gio_giao=gio,
                xuat_phat=d["xuat_phat"],
                ve_tram=(goc + pd.Timedelta(minutes=float(c.ve_tram))).isoformat(),
            )
        )
    for o in kq["doi"]:
        d["don_doi_dot"].append(
            dict(
                order_id=str(o),
                do_gap_gio=float((han[o] - t_w) / 60),
                so_lan_bi_doi=int(dem[o]) + 1,
                ly_do="Không có shipper rảnh"
                if not san
                else "Giới hạn phân công của đợt",
            )
        )
    if sorted(giao + [str(o) for o in kq["doi"]]) != sorted(map(str, hang.order_id)):
        raise ValueError("Kế hoạch W1 bị mất hoặc lặp mã đơn")
    if kq["doi"] and d["trang_thai"] == "OK":
        d["trang_thai"] = "THIEU_NANG_LUC"
    d["chi_so"].update(
        so_don_tre=tre,
        tong_km=sum(x["km"] for x in d["phuong_an"]),
        do_lech_tai_CV=float(np.std(tai) / np.mean(tai)) if sum(tai) else 0.0,
    )
    return d


# [AI] Prompt (diễn giải): "Đối soát mã chuyến cuối cùng sau KB3 và tách đơn bị thu hồi khỏi giao thành công."
def _hoan_tat_w1(ds, ra, cau_hinh, cac_khu, logs):
    cuoi = {str(o): int(i) for o, i in zip(ra.order_id, ra.ma_chuyen)}
    thu_hoi = set(ra.loc[ra.xao_tron, "order_id"].astype(str))
    da_giao = set()
    for d in ds:
        for t in d["phuong_an"]:
            tra = [o for o in t["don"] if cuoi[o] != t["ma_chuyen"]]
            if not set(tra) <= thu_hoi:
                raise ValueError("Đơn đổi chuyến không có cờ xáo trộn")
            t["don_thu_hoi"] = tra
            t["don_da_giao"] = [o for o in t["don"] if cuoi[o] == t["ma_chuyen"]]
            da_giao.update(t["don_da_giao"])
            if tra:
                logs.append(
                    dict(
                        ngay=d["ngay"],
                        dot=d["dot"],
                        khu=d["khu"],
                        ma_chuyen=t["ma_chuyen"],
                        ly_do="KB3_THU_HOI",
                        don=tra,
                    )
                )
        if d["don_doi_dot"]:
            logs.append(
                dict(
                    ngay=d["ngay"],
                    dot=d["dot"],
                    khu=d["khu"],
                    trang_thai=d["trang_thai"],
                    ly_do="DOI_DOT",
                    so_don=len(d["don_doi_dot"]),
                )
            )
    if da_giao != {o for o, i in cuoi.items() if i >= 0}:
        raise ValueError("Kết quả W1 lệch với đơn giao cuối kỳ")
    co = {(d["ngay"], d["dot"], d["khu"]) for d in ds}
    lich = tao_dot(cau_hinh.bat_dau_goc, cau_hinh.gio_ket_thuc, cau_hinh.buoc_phu)
    for ngay in sorted(pd.to_datetime(ra.ngay).unique()):
        ngay = pd.Timestamp(ngay)
        for j, (bd, w) in enumerate(lich, 1):
            for z in cac_khu:
                if (ngay.strftime("%m-%d"), j, z) not in co:
                    ds.append(
                        _dot_w1(
                            ngay,
                            j,
                            z,
                            w,
                            ngay + pd.Timedelta(minutes=bd),
                            cau_hinh.t_cho[w],
                        )
                    )
    ds.sort(key=lambda d: (d["ngay"], d["dot"], d["khu"]))
    return ds


# [AI] Prompt (diễn giải): "Ghép các đoạn A* theo thứ tự điểm giao, đánh dấu đoạn thiếu đường thay vì vẽ sai."
def _ve_tuyen_w1(ds, kc, hub):
    from .osm import astar

    for d in ds:
        for t in d["phuong_an"]:
            diem = np.array([hub, *t["diem"], hub])
            nut = kc.nut(diem[:, 0], diem[:, 1])
            t["duong_osm"] = []
            t["doan_thieu"] = []
            for i, (u, v) in enumerate(zip(nut, nut[1:])):
                _, path, _ = astar(kc.G, u, v)
                if not path:
                    t["doan_thieu"].append(i)
                t["duong_osm"].append(
                    [
                        [float(kc.G.nodes[n]["y"]), float(kc.G.nodes[n]["x"])]
                        for n in path or []
                    ]
                )


# [AI] Prompt: "Cho W1 lấy KetQuaDot theo ngày, đợt và khu đề xuất, có thể lọc khu gốc."
def lay_ket_qua(bao_cao, ngay, dot, khu=0, khu_goc=None) -> KetQuaDot:
    """Ghép các chuyến trong cùng số đợt. Không cộng CV của các lượt."""
    # [AI] Prompt (diễn giải): "Tra cứu một đợt từ báo cáo trong bộ nhớ, thư mục kết quả hoặc tệp JSON."
    if isinstance(bao_cao, (str, Path)):
        tep = Path(bao_cao)
        if tep.is_dir():
            tep = tep / "bao_cao.json"
        bao_cao = json.loads(tep.read_text(encoding="utf8"))
    if "dot" not in bao_cao:
        raise ValueError(
            "Báo cáo thiếu nhật ký đợt. Hãy chạy lại mô phỏng W2, không dùng thuc_te."
        )
    if bao_cao.get("cau_hinh", {}).get("lich") == "tram" and khu_goc is not None:
        raise ValueError("Lịch trạm dùng khu đề xuất, bỏ khu_goc")
    ds = [
        d
        for d in bao_cao["dot"]
        if (d["ngay"], d["dot"], d["khu"]) == (ngay, dot, khu)
        and (khu_goc is None or d["khu_goc"] == khu_goc)
    ]
    if not ds:
        raise KeyError((ngay, dot, khu, khu_goc))
    if len(ds) == 1:
        return {k: ds[0][k] for k in KetQuaDot.__annotations__}
    from statistics import mean, pstdev

    phan = next(n["shipper"] for n in bao_cao["ngay"] if n["ngay"] == ngay)
    tai = dict.fromkeys(phan.get(khu, phan.get(str(khu))), 0)
    tuyen = [t for d in ds for t in d["phuong_an"]]
    for t in tuyen:
        tai[t["shipper"]] += t["so_don"]
    ma = next(
        s
        for s in ["PHUONG_AN_DU_PHONG", "THIEU_NANG_LUC", "OK"]
        if any(d["trang_thai"] == s for d in ds)
    )
    return {
        "tram": ds[0]["tram"],
        "ngay": ngay,
        "dot": dot,
        "khu": khu,
        "trang_thai": ma,
        "phuong_an": tuyen,
        "don_doi_dot": [r for d in ds for r in d["don_doi_dot"]],
        "chi_so": {
            "so_don_tre": sum(d["chi_so"]["so_don_tre"] for d in ds),
            "tong_km": sum(t["km"] for t in tuyen),
            "do_lech_tai_CV": pstdev(tai.values()) / mean(tai.values())
            if sum(tai.values())
            else 0.0,
        },
    }


# [AI] Prompt: "Lưu báo cáo và nhật ký theo cấu trúc repo chung."
def luu(bao_cao, thu_muc):
    """Ghi báo cáo JSON và hai nhật ký JSONL theo từng lần chạy."""
    thu_muc = Path(thu_muc)
    thu_muc.mkdir(parents=True, exist_ok=True)
    for ten in ("dot", "ngoai_le"):
        with (thu_muc / f"{ten}.jsonl").open("w", encoding="utf8") as f:
            for ban_ghi in bao_cao[ten]:
                f.write(json.dumps(ban_ghi, allow_nan=False, ensure_ascii=False) + "\n")
    (thu_muc / "bao_cao.json").write_text(
        json.dumps(bao_cao, ensure_ascii=False, allow_nan=False, indent=2),
        encoding="utf8",
    )


# [AI] Prompt: "Chạy theo khoảng ngày truyền vào, chỉ lấy các ngày thuộc tập đã chọn."
def loc_ngay(df, tu_ngay=None, den_ngay=None):
    if tu_ngay and den_ngay and tu_ngay > den_ngay:
        raise ValueError("Ngày bắt đầu sau ngày kết thúc")
    if tu_ngay:
        df = df[df.ngay.dt.date >= tu_ngay]
    if den_ngay:
        df = df[df.ngay.dt.date <= den_ngay]
    if df.empty:
        raise ValueError("Không có đơn trong khoảng ngày thuộc tập đã chọn")
    return df


# [AI] ChatGPT, 02/01/2027, người yêu cầu: W2 – Nguyễn Quang Trung Kiên.
# [AI] Prompt (diễn giải): "Nối lịch trạm, tham số từ train và dự báo theo mã đơn với bộ chạy lại của TN."
# [AI] ChatGPT, 02/01/2027, người yêu cầu: W2 – Nguyễn Quang Trung Kiên.
# [AI] Prompt (diễn giải): "Đọc dữ liệu thực tế đúng tập và ngày, giữ thứ tự giao và tính hai đối chứng của TN."
def du_lieu_doi_chung(root, df, tap, cot):
    goc = pd.read_parquet(
        root / "don.parquet", columns=["order_id", *cot], filters=[("tap", "=", tap)]
    )
    goc["order_id"] = goc.order_id.astype(str)
    kq = df.merge(goc, how="left", on="order_id", validate="one_to_one")
    if kq[cot].isna().any().any():
        raise ValueError("Thiếu thời gian giao hoặc nhãn cho đối chứng")
    return kq


# [AI] Prompt (diễn giải): "Xuất kết quả đối chứng theo giờ thật và giờ tính lại, không đưa nhãn vào điều phối."
def chay_thuc_te(args, df, hub, v, tdv, cho, dot, duoi):
    if args.kich_ban != "KB1":
        raise ValueError(
            "thuc_te chỉ áp dụng KB1 vì lịch sử không mô phỏng shipper nghỉ"
        )
    d = du_lieu_doi_chung(Path(args.data), df, args.tap, ["t_giao"])
    r = tinh_lai_thuc_te(tach_chuyen(d, hub), v, tdv, cho, dot, hub)
    bc = {
        "cau_hinh": {
            "tap": args.tap,
            "phuong_an": "thuc_te",
            "lich": "tram",
            "dot": dot,
            "t_cho": cho,
        },
        "dau_vao": len(r),
        "gio_thuc_te": tong_hop_thuc_te(r, "t_giao"),
        "tinh_lai": tong_hop_thuc_te(r, "t_tinh"),
    }
    folder = GOC / "outputs/logs" / f"TB_tram_{args.tap}_thuc_te_KB1{duoi}"
    folder.mkdir(parents=True, exist_ok=True)
    r[
        [
            "order_id",
            "ngay",
            "courier_id",
            "chuyen",
            "han_giao",
            "t_giao",
            "t_tinh",
            "km_chang",
        ]
    ].to_json(folder / "don.jsonl", orient="records", lines=True, date_format="iso")
    (folder / "bao_cao.json").write_text(
        json.dumps(bc, ensure_ascii=False, allow_nan=False, indent=2), encoding="utf8"
    )
    print(bc)
    print(folder)


# [AI] ChatGPT, 02/01/2027, người yêu cầu: W2 – Nguyễn Quang Trung Kiên.
# [AI] Prompt (diễn giải): "Đọc H và lambda theo so_sanh của notebook 09, ưu tiên H từ CLI."
def tham_so_phuong_an(b, pa, h_cli):
    if not isinstance(b, dict) or not isinstance(b.get("so_sanh", {}), dict):
        raise ValueError("Kiểm tra tham_so_B.json và so_sanh")
    phan_cum = pa in ("gmm", "kmeans")
    so_sanh = b.get("so_sanh", {}).get(pa, {}) if phan_cum or pa == "khong_do_gap" else {}
    if not isinstance(so_sanh, dict):
        raise ValueError(f"Sai cấu hình so_sanh.{pa}")
    h_goc = b.get("H_phut", 360) if b else (240 if pa == "khong_do_gap" else 360)
    h = h_cli if h_cli is not None else so_sanh.get("H_phut", h_goc)
    lam = so_sanh.get("lam", 0.03) if phan_cum else None
    if type(h) not in (int, float) or not math.isfinite(h) or h <= 0:
        raise ValueError("H_phut phải hữu hạn và dương")
    if phan_cum and (type(lam) not in (int, float) or not math.isfinite(lam) or lam < 0):
        raise ValueError("lambda phải hữu hạn và không âm")
    return float(h), lam


# [AI] Prompt (diễn giải): "Chọn tham số theo lịch trạm và gọi bộ điều phối từ dispatch qua chay_lai."
def chay_tram(args, df, cfg, nghi, duoi):
    root = Path(args.data)
    tham_so = root / "tham_so_B.json"
    b = json.loads(tham_so.read_text(encoding="utf-8-sig")) if tham_so.is_file() else {}
    h, lam = tham_so_phuong_an(b, args.phuong_an, args.h_phut)
    if b.get("Z", len(cfg["ty_le"])) != len(cfg["ty_le"]):
        raise ValueError("Z khác phan_vung.json")
    train = pd.read_parquet(root / "don.parquet", filters=[("tap", "=", "train")])
    train = train[train.tram == cfg["tram"]]
    tr = tach_chuyen(train, cfg["hub"])
    dot = dot_tram(tr)
    q = int(np.ceil(tr.groupby(["courier_id", "ngay", "chuyen"]).size().quantile(0.95)))
    v, tdv = cfg["lich"][0]["v"], cfg["lich"][0]["t_dv"] * 60
    cho = uoc_luong_t_cho(tr, v, tdv, dot)
    if args.phuong_an == "thuc_te":
        return chay_thuc_te(args, df, cfg["hub"], v, tdv, cho, dot, duoi)
    tep = root / "nguy_co_tre.parquet"
    # [AI] Prompt (diễn giải): "Chỉ dùng nhãn thật cho đối chứng mức trần theo notebook 09."
    if args.phuong_an == "muc_tran":
        tran = du_lieu_doi_chung(root, df, args.tap, ["tre"])
        df = tran.drop(columns="tre").assign(nguy_co_tre=tran.tre.clip(0.02, 0.98))
    elif args.phuong_an == "khong_p_o":
        df = df.assign(nguy_co_tre=cfg["ty_le_tram"])
    elif tep.is_file():
        p = pd.read_parquet(tep, columns=["order_id", "p_o"])
        p["order_id"] = p.order_id.astype(str)
        df = df.copy()
        # [AI] Prompt (diễn giải): "Kiểm tra tính duy nhất của mã đơn trước khi ánh xạ xác suất trễ."
        p = p.set_index("order_id")
        if not p.index.is_unique:
            raise ValueError("Trùng order_id trong bảng dự báo nguy cơ trễ")
        df["nguy_co_tre"] = df.order_id.map(p["p_o"])
    don, loai, logs = chuan_bi_don(
        df,
        cfg["gan"],
        cfg["tam"],
        cfg["tam_aoi"],
        cfg["lich_su"],
        tam_tp=cfg["hub"],
        ty_le_tram=cfg["ty_le_tram"],
    )
    if don.empty:
        raise ValueError("Không còn đơn hợp lệ sau kiểm tra tọa độ")
    don["p_o"] = don.nguy_co_tre
    gan = dict(zip(don.aoi_id, don.khu))
    pa = {"muc_tran": "de_xuat", "khong_p_o": "de_xuat"}.get(
        args.phuong_an, args.phuong_an
    )
    ts = ThamSoB(
        Q=q, H=h, v=v, t_dv=tdv, hub=cfg["hub"], tsp=args.tsp, seed=args.seed
    )
    # [AI] Prompt (diễn giải): "Dùng đồ thị GraphML cục bộ của TN khi được chọn, không tự tải mạng."
    if lam is not None:
        ts.lam = lam
    do_thi = getattr(args, "osm", None)
    if do_thi is not None:
        if not do_thi.is_file():
            raise ValueError("Không tìm thấy tệp GraphML")
        try:
            from .osm import tai_do_thi, KhoangCachDuong

            ts.ham_kc = KhoangCachDuong(tai_do_thi(do_thi))
        except ImportError as exc:
            raise ValueError("Cần cài osmnx và networkx để dùng --osm") from exc
        duoi += "_osm"
    ds_w1 = []
    cau_hinh = CauHinh(ts, dot, cho, pa, nhat_ky_w1=ds_w1)
    ra, nk = chay_lai(
        don,
        gan,
        cfg["ty_le"],
        cau_hinh,
        seed=args.seed,
        nghi_giua_ngay=nghi,
    )
    if len(ra) + len(loai) != len(df) or ra.order_id.duplicated().any():
        raise ValueError("Lỗi bảo toàn đơn")
    _hoan_tat_w1(ds_w1, ra, cau_hinh, cfg["ty_le"], logs)
    if do_thi is not None:
        _ve_tuyen_w1(ds_w1, ts.ham_kc, ts.hub)
    if (nk["dot"] > 0).any():
        tong = tong_hop(ra, nk, h)
    else:
        tong = dict(chua_giao=len(ra), so_don_tre=len(ra), ty_le_tre=1.0, tong_km=0.0)
    tong.update(
        dau_vao=len(df), cach_ly=len(loai), da_giao=int(ra.t_giao_sim.notna().sum())
    )
    thong_tin = dict(
        lich="tram",
        hub=cfg["hub"],
        osm=do_thi.name if do_thi else None,
        phuong_an=args.phuong_an,
        bo_giai=pa,
        kich_ban="KB3" if nghi else "KB1",
        tap=args.tap,
        nghi=nghi,
        seed=args.seed,
        H_phut=h,
        lam=lam,
        Q=q,
        v=v,
        t_dv_phut=tdv,
        dot=dot,
        t_cho=cho,
        tsp=args.tsp,
        co_tham_so_B=tham_so.is_file(),
        co_bang_du_bao=tep.is_file(),
        so_don_dung_lich_su=int(
            sum(
                x["ly_do"] in ("DUNG_TY_LE_TRAM", "DUNG_TY_LE_LICH_SU_AOI")
                for x in logs
            )
        ),
    )
    if args.tsp != "2opt":
        duoi += "_" + args.tsp
    folder = (
        GOC
        / "outputs/logs"
        / f"TB_tram_{args.tap}_{args.phuong_an}_{args.kich_ban}_{round(100 * nghi)}pct_seed{args.seed}_H{h:g}{duoi}"
    )
    folder.mkdir(exist_ok=True, parents=True)
    with (folder / "dot.jsonl").open("w", encoding="utf8") as f:
        for d in ds_w1:
            f.write(json.dumps(d, ensure_ascii=False, allow_nan=False) + "\n")
    ra.to_json(
        folder / "don.jsonl",
        orient="records",
        lines=True,
        date_format="iso",
        force_ascii=False,
    )
    nk.to_json(
        folder / "chuyen.jsonl",
        orient="records",
        lines=True,
        date_format="iso",
        force_ascii=False,
    )
    for row in nk.loc[nk["dot"] > 0].to_dict("records"):
        if row["trang_thai"] != "OK":
            logs.append(
                {k: row[k] for k in ["ngay", "dot", "khu", "trang_thai", "ma_chuyen"]}
            )
    pd.DataFrame(logs).to_json(
        folder / "ngoai_le.jsonl",
        orient="records",
        lines=True,
        date_format="iso",
        force_ascii=False,
    )
    (folder / "bao_cao.json").write_text(
        json.dumps(
            dict(cau_hinh=thong_tin, tong_hop=tong, dot=ds_w1),
            ensure_ascii=False,
            allow_nan=False,
            indent=2,
        ),
        encoding="utf8",
    )
    print("TB | lịch trạm TN |", thong_tin)
    print(tong)
    print(folder)


# [AI] Prompt (diễn giải): "Chọn lịch chạy TB theo tập và kịch bản, tách kết quả từng seed."
def chay_lenh(args):
    nghi = (
        args.nghi if args.nghi is not None else (0.1 if args.kich_ban == "KB3" else 0.0)
    )
    if (args.kich_ban == "KB1" and nghi) or (args.kich_ban == "KB3" and not nghi):
        raise ValueError("KB1 không nghỉ, KB3 nghỉ 0.1 hoặc 0.2")
    if args.osm and (args.lich != "tram" or args.phuong_an == "thuc_te"):
        raise ValueError("--osm chỉ dùng mô phỏng lịch trạm")
    df, cfg = doc_du_lieu(args.data, "TB", args.tap)
    df = loc_ngay(df, args.tu_ngay, args.den_ngay)
    duoi = (
        f"_{df.ngay.min():%m%d}-{df.ngay.max():%m%d}"
        if args.tu_ngay or args.den_ngay
        else ""
    )
    if args.lich == "tram":
        return chay_tram(args, df, cfg, nghi, duoi)
    if args.tsp != "2opt":
        raise ValueError("--tsp ortools cần --lich tram")
    if args.phuong_an != "de_xuat":
        raise ValueError("Phương án này cần --lich tram")
    if args.h_phut is None:
        args.h_phut = H_PHUT
    b = chay_lai_khung(
        df, cfg, seed=args.seed, nghi=nghi, phuong_an="tiet_kiem", h_phut=args.h_phut
    )
    folder = (
        GOC
        / "outputs/logs"
        / f"TB_{args.tap}_tiet_kiem_{args.kich_ban}_{round(100 * nghi)}pct_seed{args.seed}_H{args.h_phut}{duoi}"
    )
    luu(b, folder)
    print(
        "W2 | TB | THỬ KHUNG | lịch từng khu gốc |",
        len(b["ngay"]),
        "ngày |",
        len(b["dot"]),
        "lượt",
    )
    print(b["tong_hop"])
    print(folder)


# [AI] Prompt: "Dùng chung tham số W2 cho main và mô-đun replay."
def tuy_chon(ap):
    ap.add_argument(
        "--lich",
        choices=["khu_goc", "tram"],
        default="tram",
        help="Lịch thử W2 hoặc lịch trạm của TN",
    )
    ap.add_argument(
        "--tap",
        choices=["test", "val"],
        default="test",
        help="Mặc định test. Dùng --tap val khi phát triển.",
    )
    ap.add_argument(
        "--h-phut",
        type=int,
        default=None,
        help="Ghi đè thời lượng tối đa một chuyến theo phút",
    )
    ap.add_argument(
        "--tsp",
        choices=["2opt", "ortools"],
        default="2opt",
        help="Lịch trạm, 2opt theo notebook 10",
    )
    ap.add_argument(
        "--osm",
        type=Path,
        metavar="GRAPHML",
        help="Đồ thị đường bộ cục bộ cho lịch trạm",
    )
    ap.add_argument("--tu-ngay", type=date.fromisoformat, metavar="YYYY-MM-DD")
    ap.add_argument("--den-ngay", type=date.fromisoformat, metavar="YYYY-MM-DD")
    ap.add_argument("--data", type=Path, default=DATA)
    ap.add_argument("--nghi", type=float, choices=[0, 0.1, 0.2])


# [AI] Prompt: "Hỗ trợ lệnh chạy từ thư mục gốc, mặc định TB."
def main():
    ap = argparse.ArgumentParser(description="W2 – kiểm tra luồng Tân Bình")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument(
        "--phuong-an",
        choices=[
            "thuc_te",
            "xoay_vong",
            "gmm",
            "khong_do_gap",
            "kmeans",
            "khong_p_o",
            "de_xuat",
            "muc_tran",
        ],
        default="de_xuat",
    )
    ap.add_argument("--kich-ban", choices=["KB1", "KB3"])
    tuy_chon(ap)
    args = ap.parse_args()
    args.kich_ban = args.kich_ban or ("KB3" if args.nghi else "KB1")
    try:
        chay_lenh(args)
    except (KeyError, ValueError, OSError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    main()
