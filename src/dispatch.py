# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.5, 01/01/2027, người yêu cầu: TN).
# [AI] Prompt: "Viết module bài toán B theo mục 3.2 và 6.5 của đặc tả: gộp đơn cùng toạ độ thành điểm dừng, tính phạt
#              P(s_o, p_o) (M nếu dời là chắc chắn trễ, ngược lại p_o / s_o), chọn điểm dừng vừa năng lực, chọn số
#              shipper k_w nhỏ nhất khả thi, phân cụm GMM (so sánh K-means có trọng số) rồi gán có sức chứa bằng MIP
#              (HiGHS), xếp thứ tự giao bằng OR-Tools (dự phòng láng giềng gần nhất + 2-opt), bỏ bớt điểm dừng khi
#              vượt thời lượng. Thêm các đối chứng: chia xoay vòng, Clarke–Wright, không xét độ gấp."
"""Bài toán B: chia đơn của một khu trong một đợt cho các shipper đang ở trạm (mục 3.2, 6.5 của đặc tả).

Đơn vị: thời gian tính bằng phút kể từ 00:00 của ngày, khoảng cách bằng km.
Khoảng cách mặc định là đường chim bay nhân `rho`; `v` ước lượng ở notebook 03 đã gộp độ vòng của đường nên `rho = 1`.
Có thể thay bằng khoảng cách đường thật (OSM) qua tham số `ham_kc`.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd

M_LON = 1e6  # phạt M: dời là chắc chắn trễ


# ---------------------------------------------------------------- tham số, khoảng cách

@dataclass
class ThamSoB:
    Q: int                      # sức chứa (đơn mỗi chuyến)
    H: float                    # thời lượng tối đa một chuyến (phút)
    v: float                    # km/h
    t_dv: float                 # phút mỗi điểm dừng
    hub: tuple[float, float]    # (lat, lng) của trạm
    rho: float = 1.0
    tsp: str = "ortools"        # 'ortools' hoặc '2opt'
    tsp_gioi_han_s: float = 1.0
    seed: int = 0
    chon_k: str = "tot_nhat"    # 'nho_nhat': k nhỏ nhất khả thi; 'tot_nhat': k có (số đơn trễ + lam·km) nhỏ nhất
    lam: float = 0.05           # λ: số đơn trễ quy đổi cho 1 km
    doi_diem_tre: bool = False  # bước 5 mở rộng: dời điểm sẽ trễ nhưng chưa thuộc nhóm M
    so_le: int = 4              # số chữ số thập phân khi làm tròn toạ độ để gộp điểm dừng (4 ≈ 11 m)
    chen: str = "nha"           # 'nha': chèn vào cụm nhà trước; 'toan_cuc': vị trí tăng km ít nhất trên mọi tuyến
    ham_kc: Callable | None = None   # ham_kc(lat, lng) -> ma trận km (n x n), điểm 0 là trạm


def km_chim_bay(lat1, lng1, lat2, lng2):
    lat1, lng1, lat2, lng2 = map(np.radians, (lat1, lng1, lat2, lng2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lng2 - lng1) / 2) ** 2
    return 2 * 6371 * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def ma_tran_kc(lat: np.ndarray, lng: np.ndarray, ts: ThamSoB) -> np.ndarray:
    """Ma trận km giữa trạm (chỉ số 0) và các điểm (1..n)."""
    la = np.r_[ts.hub[0], lat]
    ln = np.r_[ts.hub[1], lng]
    if ts.ham_kc is not None:
        return ts.ham_kc(la, ln)
    return km_chim_bay(la[:, None], ln[:, None], la[None, :], ln[None, :]) * ts.rho


def _phang(lat, lng, hub):
    """Toạ độ phẳng (km) quanh trạm, dùng cho phân cụm."""
    x = (np.asarray(lng) - hub[1]) * 111.320 * math.cos(math.radians(hub[0]))
    y = (np.asarray(lat) - hub[0]) * 110.574
    return np.c_[x, y]


# ---------------------------------------------------------------- lộ trình

def thoi_gian_lo_trinh(thu_tu: list[int], D: np.ndarray, bat_dau: float, ts: ThamSoB):
    """thu_tu: chỉ số điểm (1..n) theo thứ tự giao. Trả (giờ giao từng điểm, km cả chuyến gồm đường về, phút về trạm)."""
    t, truoc, km, gio = bat_dau, 0, 0.0, []
    for i in thu_tu:
        km += D[truoc, i]
        t += D[truoc, i] * 60 / ts.v + ts.t_dv
        gio.append(t)
        truoc = i
    km += D[truoc, 0]
    return np.array(gio), km, t + D[truoc, 0] * 60 / ts.v


def _tsp_2opt(D: np.ndarray, nut: list[int]) -> list[int]:
    """Láng giềng gần nhất từ trạm rồi 2-opt trên chu trình kín (trạm -> ... -> trạm)."""
    if len(nut) <= 2:
        return sorted(nut, key=lambda i: D[0, i])
    con, tour, hien = set(nut), [0], 0
    while con:
        k = min(con, key=lambda i: D[hien, i])
        tour.append(k); con.remove(k); hien = k
    tour.append(0)
    # [AI] Prompt: "2-opt bị lặp vô hạn khi D không đối xứng (khoảng cách đường thật có đường một chiều). Khi D không
    #              đối xứng, cộng thêm phần chênh của đoạn bị đảo chiều vào độ lợi; D đối xứng thì giữ nguyên như cũ."
    doi_xung = np.allclose(D, D.T)
    tot = True
    while tot:
        tot = False
        for a in range(1, len(tour) - 2):
            for b in range(a + 1, len(tour) - 1):
                p, q, r, s = tour[a - 1], tour[a], tour[b], tour[b + 1]
                chenh_doan = 0.0
                if not doi_xung:
                    doan = tour[a:b + 1]
                    chenh_doan = sum(D[y, x] - D[x, y] for x, y in zip(doan[:-1], doan[1:]))
                if D[p, r] + D[q, s] + chenh_doan < D[p, q] + D[r, s] - 1e-9:
                    tour[a:b + 1] = tour[a:b + 1][::-1]
                    tot = True
    return tour[1:-1]


def _tsp_ortools(D: np.ndarray, nut: list[int], gioi_han_s: float) -> list[int] | None:
    from ortools.constraint_solver import pywrapcp, routing_enums_pb2
    if len(nut) <= 2:
        return sorted(nut, key=lambda i: D[0, i])
    cac = [0] + list(nut)
    Dm = np.rint(D[np.ix_(cac, cac)] * 1000).astype(int)  # mét
    ql = pywrapcp.RoutingIndexManager(len(cac), 1, 0)
    mh = pywrapcp.RoutingModel(ql)
    cb = mh.RegisterTransitCallback(lambda i, j: int(Dm[ql.IndexToNode(i), ql.IndexToNode(j)]))
    mh.SetArcCostEvaluatorOfAllVehicles(cb)
    p = pywrapcp.DefaultRoutingSearchParameters()
    p.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    p.time_limit.FromMilliseconds(int(gioi_han_s * 1000))
    kq = mh.SolveWithParameters(p)
    if kq is None:
        return None
    i, ra = mh.Start(0), []
    while not mh.IsEnd(i):
        n = ql.IndexToNode(i)
        if n:
            ra.append(cac[n])
        i = kq.Value(mh.NextVar(i))
    return ra


def xep_thu_tu(D: np.ndarray, nut: list[int], ts: ThamSoB, nhanh: bool = False) -> tuple[list[int], bool]:
    """Trả (thứ tự, có_dùng_dự_phòng). nhanh=True: luôn dùng 2-opt (trong vòng tìm k_w)."""
    if nhanh or ts.tsp == "2opt":
        return _tsp_2opt(D, nut), False
    try:
        r = _tsp_ortools(D, nut, ts.tsp_gioi_han_s)
        if r is not None:
            return r, False
    except Exception:
        pass
    return _tsp_2opt(D, nut), True


# ---------------------------------------------------------------- bước 0–1: điểm dừng, phạt, chọn

def gop_diem_dung(don: pd.DataFrame, so_le: int = 4) -> pd.DataFrame:
    """Gộp đơn cùng toạ độ (làm tròn so_le chữ số thập phân; 4 ≈ 11 m) thành điểm dừng."""
    k = don["lat"].round(so_le).astype(str) + "_" + don["lng"].round(so_le).astype(str)
    g = don.assign(_k=k).groupby("_k", sort=False)
    dd = g.agg(lat=("lat", "mean"), lng=("lng", "mean"), so_don=("order_id", "size"), phat=("phat", "sum"),
               co_M=("co_M", "max"), s_min=("s", "min"), h_min=("h", "min"), t_nhan_min=("t_nhan", "min"),
               so_lan_bi_doi=("so_lan_bi_doi", "max"))
    dd["don"] = g["order_id"].apply(list)
    return dd.reset_index(drop=True)


def tinh_phat(don: pd.DataFrame, t_w: float, t_sau: float, cot_p: str | None) -> pd.DataFrame:
    """s_o = h_o - t_w (giờ). P = M nếu h_o < t_{w+1}; ngược lại p_o / s_o. cot_p=None: không xét độ gấp (P = 0)."""
    d = don.copy()
    d["s"] = (d["h"] - t_w) / 60
    if cot_p is None:
        d["co_M"], d["phat"] = False, 0.0
        return d
    d["co_M"] = d["h"] < t_sau
    d["phat"] = np.where(d["co_M"], M_LON, d[cot_p].clip(1e-3, 1) / d["s"].clip(lower=1e-3))
    return d


def chon_diem_dung(dd: pd.DataFrame, nang_luc: int, xet_do_gap: bool) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Bước 1. Có xét độ gấp: nhóm M còn cứu được (s >= 0) lên đầu, rồi nhóm M đã quá hạn, rồi theo phạt giảm dần,
    số lần bị dời giảm dần. Không xét độ gấp: theo thứ tự về trạm (t_nhan). Lấy phần đầu vừa nang_luc đơn."""
    if xet_do_gap:
        nhom = np.where(dd["co_M"] & (dd["s_min"] >= 0), 0, np.where(dd["co_M"], 1, 2))
        dd = dd.assign(_n=nhom, _s=np.where(nhom == 0, dd["s_min"], -dd["s_min"]))
        dd = dd.sort_values(["_n", "phat", "so_lan_bi_doi", "_s"], ascending=[True, False, False, True])
        dd = dd.drop(columns=["_n", "_s"])
    else:
        dd = dd.sort_values("t_nhan_min")
    lay = dd["so_don"].cumsum() <= nang_luc
    return dd[lay].reset_index(drop=True), dd[~lay].reset_index(drop=True)


# ---------------------------------------------------------------- bước 3: phân cụm + gán có sức chứa

def _chi_phi_cum(xy: np.ndarray, w: np.ndarray, k: int, cach: str, seed: int) -> np.ndarray:
    """Ma trận chi phí gán (n x k). GMM: -log mật độ của thành phần; K-means: bình phương khoảng cách tới tâm."""
    if k == 1:
        return np.zeros((len(xy), 1))
    if cach == "gmm":
        from scipy.stats import multivariate_normal
        from sklearn.mixture import GaussianMixture
        lap = np.repeat(xy, w.astype(int), axis=0)  # trọng số theo số đơn: lặp điểm
        g = GaussianMixture(k, covariance_type="full", init_params="k-means++", reg_covar=0.05,
                            random_state=seed, max_iter=100).fit(lap)
        return np.column_stack([-multivariate_normal(g.means_[j], g.covariances_[j], allow_singular=True).logpdf(xy)
                                for j in range(k)])
    from sklearn.cluster import KMeans
    km_ = KMeans(k, n_init=4, random_state=seed).fit(xy, sample_weight=w)
    return ((xy[:, None, :] - km_.cluster_centers_[None]) ** 2).sum(-1)


def gan_co_suc_chua(C: np.ndarray, q: np.ndarray, Q: int, uu_tien: np.ndarray | None = None,
                    gioi_han_s: float = 2.0) -> np.ndarray:
    """min Σ C_ij x_ij; mỗi điểm đúng 1 cụm; Σ q_i x_ij <= Q. MIP (HiGHS), dự phòng tham lam theo ưu tiên."""
    n, k = C.shape
    if k == 1:
        return np.zeros(n, dtype=int)
    try:
        from scipy.optimize import Bounds, LinearConstraint, milp
        from scipy.sparse import coo_matrix, vstack
        Cn = (C - C.min()) / (np.ptp(C) + 1e-9)
        cot = np.arange(n * k)
        A1 = coo_matrix((np.ones(n * k), (np.repeat(np.arange(n), k), cot)), shape=(n, n * k))
        A2 = coo_matrix((np.repeat(q, k).astype(float), (np.tile(np.arange(k), n), cot)), shape=(k, n * k))
        kq = milp(Cn.ravel(), integrality=np.ones(n * k), bounds=Bounds(0, 1),
                  constraints=[LinearConstraint(A1, 1, 1), LinearConstraint(A2, 0, Q)],
                  options={"time_limit": gioi_han_s, "disp": False})
        if kq.x is not None:
            return kq.x.reshape(n, k).argmax(1)
    except Exception:
        pass
    thu_tu = np.argsort(-uu_tien) if uu_tien is not None else np.arange(n)
    tai, gan = np.zeros(k), np.full(n, -1)
    for i in thu_tu:
        for j in np.argsort(C[i]):
            if tai[j] + q[i] <= Q:
                gan[i], tai[j] = j, tai[j] + q[i]
                break
        if gan[i] < 0:
            gan[i] = int(np.argmin(tai)); tai[gan[i]] += q[i]
    return gan


# ---------------------------------------------------------------- lõi: một đợt, một khu

@dataclass
class KetQuaChuyen:
    shipper: str
    diem: list[int]          # chỉ số điểm dừng (vào bảng dd đã chọn) theo thứ tự giao
    gio: np.ndarray          # giờ giao mỗi điểm (phút)
    km: float
    ve_tram: float


def _kha_thi(chuyen: list[int], D, bat_dau, dd, ts, xet_han: bool, nhanh: bool):
    thu_tu, _ = xep_thu_tu(D, chuyen, ts, nhanh=nhanh)
    gio, km, ve = thoi_gian_lo_trinh(thu_tu, D, bat_dau, ts)
    ok = (ve - bat_dau) <= ts.H
    if ok and xet_han:
        h = dd["h_min"].values[np.array(thu_tu) - 1]
        kip = bat_dau + D[0, np.array(thu_tu)] * 60 / ts.v + ts.t_dv <= h  # kịp nếu đi thẳng
        ok = bool(np.all(gio[kip] <= h[kip]))
    return ok, thu_tu


def _bot_diem(thu_tu: list[int], D, bat_dau, dd, ts, xet_do_gap: bool):
    """Bước 5: khi vượt H, bỏ dần điểm có độ gấp lớn nhất (không xét độ gấp: điểm về trạm muộn nhất)."""
    bo = []
    while thu_tu:
        gio, km, ve = thoi_gian_lo_trinh(thu_tu, D, bat_dau, ts)
        if ve - bat_dau <= ts.H:
            break
        cot = "s_min" if xet_do_gap else "t_nhan_min"
        x = max(thu_tu, key=lambda i: dd[cot].values[i - 1])
        thu_tu = [i for i in thu_tu if i != x]
        bo.append(x)
        thu_tu, _ = xep_thu_tu(D, thu_tu, ts, nhanh=True)
    # Mục tiêu 1 (ít đơn trễ): điểm sẽ trễ trong chuyến này nhưng chưa thuộc nhóm M (dời sang đợt sau vẫn còn kịp)
    # thì dời, để các điểm khác trong chuyến được giao sớm hơn.
    while xet_do_gap and ts.doi_diem_tre and thu_tu:
        gio, _, _ = thoi_gian_lo_trinh(thu_tu, D, bat_dau, ts)
        idx = np.array(thu_tu) - 1
        tre = (gio > dd["h_min"].values[idx]) & ~dd["co_M"].values[idx].astype(bool)
        if not tre.any():
            break
        x = thu_tu[int(np.where(tre)[0][-1])]
        thu_tu = [i for i in thu_tu if i != x]
        bo.append(x)
    return thu_tu, bo


def _gio_tuyen(r: list[int], D: np.ndarray, bat_dau: float, ts: ThamSoB):
    """Giờ giao từng điểm của tuyến r (numpy), km và phút về trạm."""
    seq = np.r_[0, r]
    chang = D[seq[:-1], seq[1:]]
    gio = bat_dau + np.cumsum(chang * 60 / ts.v + ts.t_dv)
    km = chang.sum() + D[r[-1], 0]
    return gio, km, gio[-1] + D[r[-1], 0] * 60 / ts.v


def _chen_theo_do_gap(C: np.ndarray, k: int, dd: pd.DataFrame, D: np.ndarray, bat_dau: float, ts: ThamSoB):
    """Bước 3 (đề xuất): xây k chuyến bằng cách chèn lần lượt từng điểm dừng theo thứ tự ưu tiên (dd đã sắp) vào vị
    trí tăng km ít nhất, ưu tiên cụm có chi phí C thấp nhất (cụm "nhà"). Một vị trí hợp lệ khi không vượt Q, H và không
    làm điểm nào đang kịp hạn bị trễ; điểm không thuộc nhóm M còn phải tự kịp hạn. Không chèn được thì dời.
    Trả (danh sách tuyến theo thứ tự chèn, danh sách điểm bị dời)."""
    q, h = dd["so_don"].values, dd["h_min"].values
    M = dd["co_M"].values.astype(bool)
    tuyen = [[] for _ in range(k)]
    tai = np.zeros(k)
    dung_han = [np.zeros(0, bool) for _ in range(k)]  # điểm đang kịp hạn trong từng tuyến
    bo = []
    for i in range(1, len(dd) + 1):
        xong, tot_all = False, None
        for j in np.argsort(C[i - 1]):
            if tai[j] + q[i - 1] > ts.Q:
                continue
            r = tuyen[j]
            km_cu = _gio_tuyen(r, D, bat_dau, ts)[1] if r else 0.0
            tot = None
            for vt in range(len(r) + 1):
                moi = r[:vt] + [i] + r[vt:]
                gio, km, ve = _gio_tuyen(moi, D, bat_dau, ts)
                if ve - bat_dau > ts.H:
                    continue
                idx = np.array(moi) - 1
                kip = gio <= h[idx]
                truoc = np.insert(dung_han[j], vt, False)
                if np.any(truoc & ~kip):
                    continue
                if not M[i - 1] and not kip[vt]:
                    continue
                if tot is None or km - km_cu < tot[0]:
                    tot = (km - km_cu, moi, kip)
            if tot is not None and (ts.chen == "nha" or tot_all is None or tot[0] < tot_all[0]):
                tot_all = (tot[0], tot[1], tot[2], j)
                if ts.chen == "nha":
                    break
        if tot_all is not None:
            _, moi, kip, j = tot_all
            tuyen[j], dung_han[j] = moi, kip
            tai[j] += q[i - 1]
            xong = True
        if not xong:
            bo.append(i)
    return [r for r in tuyen if r], bo


def _dem_tre_km(r: list[int], D, bat_dau, dd, ts):
    gio, km, _ = _gio_tuyen(r, D, bat_dau, ts)
    idx = np.array(r) - 1
    return int(dd["so_don"].values[idx][gio > dd["h_min"].values[idx]].sum()), km


def chia_mot_dot(don: pd.DataFrame, shipper: list[str], t_w: float, t_sau: float, bat_dau: float, ts: ThamSoB,
                 phuong_an: str = "de_xuat", cot_p: str = "p_o") -> dict:
    """Chia đơn của một khu trong đợt bắt đầu lúc t_w (phút) cho các shipper đang ở trạm.

    don: order_id, lat, lng, t_nhan (phút), h (hạn giao, phút), so_lan_bi_doi, và cột p (cot_p).
    phuong_an: 'de_xuat' (GMM), 'kmeans', 'khong_do_gap', 'xoay_vong', 'clarke_wright'.
    Trả dict: chuyen (list KetQuaChuyen), dd (bảng điểm dừng đã chọn), doi (order_id dời đợt), trang_thai, k_w, giay.
    """
    t0 = time.perf_counter()
    trang_thai = "OK"
    xet_do_gap = phuong_an not in ("khong_do_gap", "xoay_vong")
    d = tinh_phat(don, t_w, t_sau, cot_p if xet_do_gap else None)
    dd_all = gop_diem_dung(d, ts.so_le)
    if not len(shipper) or not len(dd_all):
        return dict(chuyen=[], dd=dd_all.iloc[:0], doi=list(d["order_id"]), trang_thai="OK" if not len(dd_all)
                    else "THIEU_NANG_LUC", k_w=0, giay=time.perf_counter() - t0)
    dd, du = chon_diem_dung(dd_all, len(shipper) * ts.Q, xet_do_gap)
    if len(du):
        trang_thai = "THIEU_NANG_LUC"
    D = ma_tran_kc(dd["lat"].values, dd["lng"].values, ts)
    q = dd["so_don"].values
    n = len(dd)
    nut = list(range(1, n + 1))

    if phuong_an == "xoay_vong":
        nhom = [[] for _ in shipper]
        tai = np.zeros(len(shipper))
        j = 0
        for i in nut:  # đã sắp theo thứ tự về trạm
            for _ in range(len(shipper)):
                if tai[j] + q[i - 1] <= ts.Q:
                    break
                j = (j + 1) % len(shipper)
            nhom[j].append(i); tai[j] += q[i - 1]
            j = (j + 1) % len(shipper)
        cum = [c for c in nhom if c]
    elif phuong_an == "clarke_wright":
        cum = _clarke_wright(dd, D, bat_dau, ts, len(shipper))
    else:
        cach = "kmeans" if phuong_an == "kmeans" else "gmm"
        xy = _phang(dd["lat"].values, dd["lng"].values, ts.hub)
        uu = dd["phat"].values if xet_do_gap else -dd["t_nhan_min"].values
        can_duoi = max(1, math.ceil(q.sum() / ts.Q), math.ceil(n * ts.t_dv / ts.H))
        cum, tot, bo_chen, xau = None, None, [], 0
        k_max = min(len(shipper), n)
        for k in range(min(can_duoi, k_max), k_max + 1):
            C = _chi_phi_cum(xy, q.astype(float), k, cach, ts.seed)
            if not xet_do_gap:   # không xét độ gấp: gán có sức chứa thuần tuý, chỉ kiểm tra H
                gan = gan_co_suc_chua(C, q, ts.Q, uu)
                cum = [c for c in (list(np.where(gan == j)[0] + 1) for j in range(k)) if c]
                if all(_kha_thi(c, D, bat_dau, dd, ts, False, nhanh=True)[0] for c in cum):
                    break
                continue
            ung, bo = _chen_theo_do_gap(C, k, dd, D, bat_dau, ts)
            tre_km = [_dem_tre_km(r, D, bat_dau, dd, ts) for r in ung]
            M = dd["co_M"].values.astype(bool)
            gia = (sum(t for t, _ in tre_km) + q[np.array(bo, int) - 1][M[np.array(bo, int) - 1]].sum()
                   + ts.lam * sum(x for _, x in tre_km))
            if ts.chon_k == "nho_nhat" and not bo:
                cum, bo_chen = ung, bo
                break
            if tot is None or gia < tot - 1e-9:
                cum, tot, bo_chen, xau = ung, gia, bo, 0
            else:
                xau += 1
                if xau >= 2:   # tăng k hai lần liền không giảm giá trị mục tiêu: dừng
                    break

    chuyen, bo_all, du_phong = [], [], False
    for s, c in zip(shipper, cum):
        thu_tu, dp = xep_thu_tu(D, c, ts)
        du_phong |= dp
        # Bước 4: giữ thứ tự TSP, trừ khi thứ tự lúc xây tuyến cho ít đơn trễ hơn (cùng quy tắc cho mọi phương án)
        if len(c) > 2 and _dem_tre_km(c, D, bat_dau, dd, ts) < _dem_tre_km(thu_tu, D, bat_dau, dd, ts):
            thu_tu = list(c)
        thu_tu, bo = _bot_diem(thu_tu, D, bat_dau, dd, ts, xet_do_gap)
        bo_all += bo
        if thu_tu:
            gio, km, ve = thoi_gian_lo_trinh(thu_tu, D, bat_dau, ts)
            chuyen.append(KetQuaChuyen(s, thu_tu, gio, km, ve))
    if du_phong and trang_thai == "OK":
        trang_thai = "PHUONG_AN_DU_PHONG"
    da_giao = {i for c in chuyen for i in c.diem}
    doi = [o for l in du["don"] for o in l] + [o for i in nut if i not in da_giao for o in dd["don"].values[i - 1]]
    return dict(chuyen=chuyen, dd=dd, doi=doi, trang_thai=trang_thai, k_w=len(chuyen),
                giay=time.perf_counter() - t0)


def _clarke_wright(dd: pd.DataFrame, D: np.ndarray, bat_dau: float, ts: ThamSoB, so_shipper: int) -> list[list[int]]:
    """Đối chứng 4: thuật toán tiết kiệm Clarke–Wright (1964) với ràng buộc Q, H và không làm đơn kịp hạn bị trễ."""
    n = len(dd)
    q = dd["so_don"].values
    h = dd["h_min"].values
    kip = bat_dau + D[0, 1:] * 60 / ts.v + ts.t_dv <= h
    tuyen = {i: [i] for i in range(1, n + 1)}
    cua = {i: i for i in range(1, n + 1)}
    tai = {i: q[i - 1] for i in range(1, n + 1)}

    def hop_le(r):
        gio, km, ve = thoi_gian_lo_trinh(r, D, bat_dau, ts)
        if ve - bat_dau > ts.H:
            return False
        idx = np.array(r) - 1
        return bool(np.all(gio[kip[idx]] <= h[idx][kip[idx]]))

    ii, jj = np.triu_indices(n, 1)
    tk = D[0, ii + 1] + D[0, jj + 1] - D[ii + 1, jj + 1]
    for t in np.argsort(-tk):
        i, j = int(ii[t]) + 1, int(jj[t]) + 1
        a, b = cua[i], cua[j]
        if a == b or tai[a] + tai[b] > ts.Q:
            continue
        ra, rb = tuyen[a], tuyen[b]
        moi = None
        for x, y in [(ra, rb), (ra, rb[::-1]), (ra[::-1], rb), (ra[::-1], rb[::-1])]:
            if x[-1] == i and y[0] == j or x[-1] == j and y[0] == i:
                moi = x + y
                break
        if moi is None or not hop_le(moi):
            continue
        tuyen[a] = moi; tai[a] += tai[b]
        for k in rb:
            cua[k] = a
        del tuyen[b], tai[b]
    ds = list(tuyen.values())
    if len(ds) > so_shipper:
        phat = dd["phat"].values
        ds = sorted(ds, key=lambda r: -phat[np.array(r) - 1].sum())[:so_shipper]
    return ds
