# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.5, 17/12/2026 tạo khung; 01/01/2027 viết nội dung,
#      người yêu cầu: TN).
# [AI] Prompt: "Viết bộ đánh giá và bộ chạy lại theo từng đợt (mục 6.5, 6.7 của đặc tả): tách chuyến thật từ dữ liệu,
#              ước lượng t_cho theo đợt ở mức trạm, tính lại giờ giao của cách làm thật (t_dv tính một lần mỗi điểm
#              dừng), kiểm định bộ đánh giá trên val; hàm chay_lai mô phỏng từng ngày, từng đợt, từng khu: shipper chỉ
#              được điều khi đã về trạm, đơn dời sang đợt sau, đơn tồn cuối ngày chuyển sang ngày sau; hỗ trợ giảm số
#              shipper (KB4), shipper nghỉ giữa ngày (KB3); hàm tong_hop tính các chỉ số mục 7.1."
# [AI] Cập nhật 02/01/2027 (Claude Code, mô hình Claude Opus 5.6, người yêu cầu: TN).
# [AI] Prompt: "Thêm hai phép thử cho notebook 10: (1) shipper chỉ được điều trong giờ làm thấy được trong dữ liệu (hàm
#              ca_lam_that, tham số ca của chay_lai; không truyền ca thì kết quả giữ nguyên như cũ); (2) giữ cách chia đơn
#              thật, chỉ xếp lại thứ tự giao bằng TSP (hàm xep_lai_thuc_te). Tách phần tính chặng của tach_chuyen thành
#              _tinh_chang để hai nơi dùng chung."
# [AI] Cập nhật 02/01/2027, sau khi kiểm thử (Claude Code, mô hình Claude Opus 5.6, người yêu cầu: TN).
# [AI] Prompt: "Sửa giới hạn mà ca kiểm thử C13 tìm ra: đếm đủ đơn tồn cuối ngày." Cụ thể: ton_cuoi_ngay cộng thêm các đơn
#              nhận sau đợt cuối; nhật ký ghi thêm du_phong và ty_le_du_phong tính từ cột này, vì từ nay trạng thái là
#              THIEU_NANG_LUC khi vừa phải dời đơn vừa dùng dự phòng. Giờ giao và các chuyến không đổi.
"""Bộ đánh giá và bộ chạy lại theo từng đợt (mục 6.5, 6.7 của đặc tả).

Thời gian bên trong bộ chạy lại là số phút kể từ 00:00 của ngày đầu tiên trong giai đoạn chạy.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd

from .dispatch import ThamSoB, chia_mot_dot, km_chim_bay, ma_tran_kc, xep_thu_tu
from .zoning import phan_bo_shipper

NGHI_CHUYEN = 30  # phút: hai lần nhận hàng cách nhau hơn mức này là hai chuyến khác nhau (như notebook 03)
KHOA_CHUYEN = ["courier_id", "ngay", "chuyen"]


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


def _tinh_chang(d: pd.DataFrame, hub: tuple[float, float]) -> pd.DataFrame:
    """d đã sắp theo chuyến rồi theo thứ tự giao. Ghi thu_tu (từ 0), moi_diem (1 nếu đơn mở một điểm dừng mới so với đơn
    trước trong chuyến) và khoang_cach (km chim bay từ đơn trước, đơn đầu thì từ trạm)."""
    g = d.groupby(KHOA_CHUYEN)
    d["thu_tu"] = g.cumcount()
    d["moi_diem"] = ((d["thu_tu"] == 0) | (g["diem"].shift() != d["diem"])).astype(int)
    d["khoang_cach"] = km_chim_bay(g["lat"].shift(), g["lng"].shift(), d["lat"], d["lng"])
    dau = d["thu_tu"] == 0
    d.loc[dau, "khoang_cach"] = km_chim_bay(hub[0], hub[1], d.loc[dau, "lat"], d.loc[dau, "lng"])
    d["khoang_cach"] = d["khoang_cach"].fillna(0)
    return d


def tach_chuyen(d: pd.DataFrame, hub: tuple[float, float]) -> pd.DataFrame:
    """Như notebook 03: chuyến = chuỗi lần nhận hàng cách nhau không quá NGHI_CHUYEN phút của một shipper trong ngày;
    xuất phát = lần nhận muộn nhất; thứ tự giao = thứ tự delivery_time thật. Thêm cột diem (điểm dừng) và moi_diem
    (1 nếu đơn mở một điểm dừng mới so với đơn trước trong chuyến)."""
    d = d.sort_values(["courier_id", "ngay", "t_nhan", "order_id"]).copy()
    cach = d.groupby(["courier_id", "ngay"])["t_nhan"].diff().dt.total_seconds() / 60
    d["chuyen"] = (cach.isna() | (cach > NGHI_CHUYEN)).astype(int).groupby([d["courier_id"], d["ngay"]]).cumsum()
    d["xuat_phat"] = d.groupby(KHOA_CHUYEN)["t_nhan"].transform("max")
    d = d.sort_values(KHOA_CHUYEN + ["t_giao", "order_id"])
    d["diem"] = d["lat"].round(4).astype(str) + "_" + d["lng"].round(4).astype(str)
    d = _tinh_chang(d, hub)
    dau = d["thu_tu"] == 0
    d["phut"] = d.groupby(KHOA_CHUYEN)["t_giao"].diff().dt.total_seconds() / 60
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


# [AI] Prompt (02/01/2027): "Viết xep_lai_thuc_te: giữ nguyên shipper, chuyến, giờ xuất phát và các đơn của từng chuyến
#              thật, chỉ gộp đơn cùng điểm dừng và xếp lại thứ tự giao bằng TSP; trả bảng cùng dạng với tach_chuyen để
#              đưa vào tinh_lai_thuc_te."
def xep_lai_thuc_te(tr: pd.DataFrame, ts: ThamSoB) -> pd.DataFrame:
    """Giữ cách chia đơn thật, chỉ xếp lại thứ tự giao của từng chuyến bằng TSP trên các điểm dừng. Cho biết riêng bước xếp
    lộ trình giảm được bao nhiêu trễ và km, khi cách chia đơn không đổi."""
    phan = []
    for _, y in tr.groupby(KHOA_CHUYEN, sort=False):
        dd = y.groupby("diem", sort=False)[["lat", "lng"]].mean()
        thu_tu, _ = xep_thu_tu(ma_tran_kc(dd["lat"].values, dd["lng"].values, ts), list(range(1, len(dd) + 1)), ts)
        vi_tri = pd.Series(range(len(dd)), index=dd.index[np.array(thu_tu) - 1])
        phan.append(y.assign(vi_tri=y["diem"].map(vi_tri)))
    d = pd.concat(phan).sort_values(KHOA_CHUYEN + ["vi_tri", "order_id"]).drop(columns="vi_tri")
    return _tinh_chang(d, ts.hub)


def kiem_dinh_bo_danh_gia(r: pd.DataFrame) -> dict:
    sai = (r["t_tinh"] - r["t_giao"]).dt.total_seconds() / 60
    return dict(MAE_phut=float(sai.abs().mean()), sai_so_tuyet_doi_trung_vi=float(sai.abs().median()),
                sai_so_trung_vi=float(sai.median()), tre_that=float(r["tre"].mean()),
                tre_tinh_lai=float(r["tre_tinh"].mean()), chenh_lech_tre=float(r["tre_tinh"].mean() - r["tre"].mean()),
                khop_nhan=float((r["tre_tinh"] == r["tre"]).mean()))


# [AI] Prompt (02/01/2027): "Viết ca_lam_that: dữ liệu không ghi giờ làm của shipper, nên lấy giờ làm thấy được: vào ca là lần
#              nhận hàng đầu tiên trong ngày (trước đợt gốc thứ hai thì coi như có mặt từ đợt đầu), ra ca là lần giao cuối
#              cùng trong ngày; ra_ca=False thì ở lại đến hết đợt cuối."
def ca_lam_that(don: pd.DataFrame, bat_dau_goc: list[str], ra_ca: bool = True) -> dict:
    """Giờ làm của từng shipper mỗi ngày, suy từ dữ liệu. Trả (ngày, courier_id) -> (phút vào ca, phút ra ca), tính từ 00:00.
    Đơn giao sang ngày sau không cho biết giờ ra ca của ngày nhận nên bỏ qua; nhận hàng sau lần giao cuối thì lấy giờ nhận."""
    giao = (don["t_giao"] - don["ngay"]).dt.total_seconds() / 60
    d = pd.DataFrame(dict(ngay=don["ngay"], s=don["courier_id"].astype(str), nhan=_phut(don["t_nhan"]),
                          giao=giao.where(giao < 1440)))
    g = d.groupby(["ngay", "s"]).agg(vao=("nhan", "min"), nhan_cuoi=("nhan", "max"), giao_cuoi=("giao", "max"))
    vao = g["vao"].where(g["vao"] >= hhmm_sang_phut(bat_dau_goc[1]), 0.0)
    ra = g[["nhan_cuoi", "giao_cuoi"]].max(axis=1) if ra_ca else pd.Series(1440.0, index=g.index)
    return {(pd.Timestamp(n), s): (float(a), float(b)) for (n, s), a, b in zip(g.index, vao, ra)}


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


def chay_lai(don: pd.DataFrame, gan_khu: dict, ty_le: dict[int, float], cfg: CauHinh, K: int | None = None,
             seed: int = 0, nghi_giua_ngay: float = 0.0, gio_nghi: str = "12:00", bot_ty_le: float = 0.0,
             ca: dict | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Chạy lại một giai đoạn (val hoặc test).

    don: order_id, courier_id, aoi_id, lat, lng, t_nhan, han_giao, ngay và cột p (cfg.cot_p).
    gan_khu: aoi_id -> khu (bài toán A). ty_le: khu -> tỷ lệ tải (chia shipper).
    K: nếu có, mỗi ngày chỉ giữ min(K, số shipper thật) shipper, chọn ngẫu nhiên (KB4).
    bot_ty_le: bớt ngẫu nhiên tỷ lệ này số shipper mỗi ngày (KB2).
    nghi_giua_ngay: tỷ lệ shipper nghỉ đột xuất lúc gio_nghi (KB3); đơn họ chưa giao quay về hàng chờ.
    ca: (ngày, courier_id) -> (phút vào ca, phút ra ca), xem ca_lam_that; shipper chỉ được điều ở các đợt bắt đầu trong
    khoảng này. Không truyền: mọi shipper của ngày có mặt từ đợt đầu đến đợt cuối.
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
        ra_ca = {s: math.inf for s in shipper}
        if ca is not None:
            for s in shipper:
                vao, ra_luc = ca[(pd.Timestamp(ngay), s)]
                ranh[s], ra_ca[s] = max(ranh[s], goc + vao), goc + ra_luc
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
                san = [s for s in ship_khu[z] if ranh[s] <= t_w + 1e-9 and t_w <= ra_ca[s]]
                kq = chia_mot_dot(hang, san, t_w, t_sau, t_w + cfg.t_cho[w_goc], cfg.ts, cfg.phuong_an, cfg.cot_p)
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
                                        trang_thai=kq["trang_thai"], du_phong=kq["du_phong"], k_w=kq["k_w"],
                                        so_san=len(san), giay=kq["giay"]))
                doi = set(kq["doi"])
                for o in doi:
                    so_lan[o] = so_lan.get(o, 0) + 1
                cho[z] = hang[hang["order_id"].isin(doi)][cot]
        # Tồn cuối ngày: đơn bị dời ở đợt cuối và đơn nhận sau đợt cuối, đều chờ đến đợt đầu của ngày sau
        sau_dot_cuoi = d.iloc[con_tro:]
        sau_dot_cuoi = sau_dot_cuoi.loc[sau_dot_cuoi["ngay"] == ngay, "khu"]
        for z in khu:
            nhat_ky.append(dict(ngay=ngay, dot=0, khu=z, ton_cuoi_ngay=len(cho[z]) + int((sau_dot_cuoi == z).sum())))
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
                ty_le_du_phong=float(ch["du_phong"].astype(float).mean()),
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
