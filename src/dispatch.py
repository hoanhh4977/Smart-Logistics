# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.5, 01/01/2027, người yêu cầu: TN).
# [AI] Prompt: "Viết module bài toán B theo mục 3.2 và 6.5 của đặc tả: gộp đơn cùng toạ độ thành điểm dừng, tính phạt
#              P(s_o, p_o) (M nếu dời là chắc chắn trễ, ngược lại p_o / s_o), chọn điểm dừng vừa năng lực, chọn số
#              shipper k_w nhỏ nhất khả thi, phân cụm GMM (so sánh K-means có trọng số) rồi gán có sức chứa bằng MIP
#              (HiGHS), xếp thứ tự giao bằng OR-Tools (dự phòng láng giềng gần nhất + 2-opt), bỏ bớt điểm dừng khi
#              vượt thời lượng. Thêm các đối chứng: chia xoay vòng, Clarke–Wright, không xét độ gấp."
# [AI] Cập nhật 02/01/2027 (Claude Code, mô hình Claude Opus 5.6, người yêu cầu: TN).
# [AI] Prompt: "Đổi phương pháp chính thành gộp điểm dừng + ưu tiên đơn gấp + Clarke–Wright." Cụ thể: de_xuat chạy
#              _clarke_wright; khong_do_gap là Clarke–Wright nguyên bản (bỏ hạn giao và mức ưu tiên); GMM và K-means
#              chuyển thành phương án so sánh 'gmm', 'kmeans' (hàm _phan_cum_roi_chen); bỏ bước gán có sức chứa bằng MIP
#              vì không còn phương án nào dùng; tên phương án lạ thì báo lỗi.
# [AI] Cập nhật 02/01/2027, sau khi kiểm thử (Claude Code, mô hình Claude Opus 5.6, người yêu cầu: TN).
# [AI] Prompt: "Sửa hai giới hạn mà ca kiểm thử B15, B16 tìm ra: tách điểm dừng có quá nhiều đơn; báo thiếu năng lực khi
#              thiếu shipper." Cụ thể: gop_diem_dung nhận thêm Q; xoay_vong dời điểm dừng khi không shipper nào còn đủ chỗ
#              (trước đây vẫn xếp, chuyến vượt Q); trạng thái chỉ đặt sau khi chốt các chuyến; trả thêm khoá du_phong để vẫn
#              biết OR-Tools lỗi khi cùng lúc phải dời đơn.
"""Bài toán B: chia đơn của một khu trong một đợt cho các shipper đang ở trạm (mục 3.2, 6.5 của đặc tả).

Phương án đề xuất: gộp điểm dừng, chọn điểm dừng theo mức ưu tiên (hạn giao, p_o), ghép chuyến bằng thuật toán tiết kiệm
Clarke–Wright có ràng buộc sức chứa, thời lượng và hạn giao, rồi xếp lại thứ tự giao của từng chuyến (TSP).

Đơn vị: thời gian tính bằng phút kể từ 00:00 của ngày, khoảng cách bằng km.
Khoảng cách mặc định là đường chim bay nhân `rho`; `v` ước lượng ở notebook 03 đã gộp độ vòng của đường nên `rho = 1`.
Có thể thay bằng khoảng cách đường thật (OSM) qua tham số `ham_kc`.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Callable

import numpy as np
import pandas as pd

M_LON = 1e6  # phạt M: dời là chắc chắn trễ
PHUONG_AN = ("de_xuat", "khong_do_gap", "gmm", "kmeans", "xoay_vong")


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
    so_le: int = 4              # số chữ số thập phân khi làm tròn toạ độ để gộp điểm dừng (4 ≈ 11 m)
    doi_diem_tre: bool = False  # bước 5 mở rộng: dời điểm sẽ trễ nhưng chưa thuộc nhóm M
    ham_kc: Callable | None = None   # ham_kc(lat, lng) -> ma trận km (n x n), điểm 0 là trạm
    # Bốn tham số dưới đây chỉ dùng cho phương án so sánh 'gmm', 'kmeans':
    seed: int = 0
    chon_k: str = "tot_nhat"    # 'nho_nhat': k nhỏ nhất khả thi; 'tot_nhat': k có (số đơn trễ + lam·km) nhỏ nhất
    lam: float = 0.05           # λ: số đơn trễ quy đổi cho 1 km
    chen: str = "nha"           # 'nha': chèn vào cụm nhà trước; 'toan_cuc': vị trí tăng km ít nhất trên mọi tuyến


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
    """Trả (thứ tự, có_dùng_dự_phòng). nhanh=True: luôn dùng 2-opt (khi bỏ bớt điểm dừng ở bước 5)."""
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

def gop_diem_dung(don: pd.DataFrame, so_le: int = 4, Q: int | None = None) -> pd.DataFrame:
    """Gộp đơn cùng toạ độ (làm tròn so_le chữ số thập phân; 4 ≈ 11 m) thành điểm dừng.

    Có Q: chỗ nào nhiều hơn Q đơn thì tách thành nhiều điểm dừng, mỗi điểm tối đa Q đơn, đơn đến hạn sớm nhất vào điểm đầu."""
    k = don["lat"].round(so_le).astype(str) + "_" + don["lng"].round(so_le).astype(str)
    if Q is not None and len(don) > Q:
        phan = (don.groupby(k)["h"].rank(method="first", na_option="bottom") - 1) // Q
        k = k.where(phan == 0, k + "_" + phan.astype(str))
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


# ---------------------------------------------------------------- kết quả một chuyến, kiểm tra thời lượng

@dataclass
class KetQuaChuyen:
    shipper: str
    diem: list[int]          # chỉ số điểm dừng (vào bảng dd đã chọn) theo thứ tự giao
    gio: np.ndarray          # giờ giao mỗi điểm (phút)
    km: float
    ve_tram: float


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


def _dem_tre_km(r: list[int], D, bat_dau, dd, ts):
    gio, km, _ = _gio_tuyen(r, D, bat_dau, ts)
    idx = np.array(r) - 1
    return int(dd["so_don"].values[idx][gio > dd["h_min"].values[idx]].sum()), km


# ---------------------------------------------------------------- bước 2–3 (đề xuất): Clarke–Wright có xét độ gấp

def _clarke_wright(dd: pd.DataFrame, D: np.ndarray, bat_dau: float, ts: ThamSoB, so_shipper: int,
                   xet_do_gap: bool = True) -> list[list[int]]:
    """Ghép chuyến bằng thuật toán tiết kiệm Clarke–Wright (1964) trên điểm dừng, trả tối đa so_shipper chuyến.

    Bước 2: mỗi điểm dừng bắt đầu là một chuyến riêng. Xét các cặp (i, j) theo mức tiết kiệm d(0,i) + d(0,j) − d(i,j)
    giảm dần; ghép hai chuyến có i, j ở đầu hoặc cuối nếu chuyến mới không vượt Q, không vượt H và không làm trễ điểm nào
    vốn kịp hạn khi đi thẳng từ trạm.
    Bước 3: số chuyến còn lại là số shipper cần điều. Nhiều hơn số shipper đang ở trạm thì giữ các chuyến có tổng phạt
    P(s_o, p_o) lớn nhất, điểm dừng của các chuyến còn lại dời đợt.

    xet_do_gap=False: Clarke–Wright nguyên bản, chỉ có ràng buộc Q, H; thừa chuyến thì giữ chuyến có đơn về trạm sớm nhất."""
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
        if not xet_do_gap:
            return True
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
        if xet_do_gap:
            phat = dd["phat"].values
            ds = sorted(ds, key=lambda r: -phat[np.array(r) - 1].sum())[:so_shipper]
        else:
            nhan = dd["t_nhan_min"].values
            ds = sorted(ds, key=lambda r: nhan[np.array(r) - 1].min())[:so_shipper]
    return ds


# ---------------------------------------------------------------- phương án so sánh: phân cụm (GMM, K-means) rồi chèn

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


def _chen_theo_do_gap(C: np.ndarray, k: int, dd: pd.DataFrame, D: np.ndarray, bat_dau: float, ts: ThamSoB):
    """Phương án 'gmm', 'kmeans': xây k chuyến bằng cách chèn lần lượt từng điểm dừng theo thứ tự ưu tiên (dd đã sắp) vào vị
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


def _phan_cum_roi_chen(dd: pd.DataFrame, D: np.ndarray, bat_dau: float, ts: ThamSoB, so_shipper: int,
                       cach: str) -> list[list[int]]:
    """Phân cụm trước, tìm đường sau (cach: 'gmm' hoặc 'kmeans'), dùng cùng bước 0–1 và 4–6 với đề xuất.

    Với mỗi k từ cận dưới max(⌈Σ đơn / Q⌉, ⌈số điểm · t_dv / H⌉) đến số shipper ở trạm: phân k cụm rồi chèn từng điểm dừng
    theo độ gấp. Giữ k có (số đơn trễ + số đơn nhóm M bị dời + λ·km) nhỏ nhất; tăng k hai lần liền không giảm thì dừng."""
    q, n = dd["so_don"].values, len(dd)
    xy = _phang(dd["lat"].values, dd["lng"].values, ts.hub)
    M = dd["co_M"].values.astype(bool)
    k_max = min(so_shipper, n)
    can_duoi = max(1, math.ceil(q.sum() / ts.Q), math.ceil(n * ts.t_dv / ts.H))
    cum, tot, xau = [], None, 0
    for k in range(min(can_duoi, k_max), k_max + 1):
        C = _chi_phi_cum(xy, q.astype(float), k, cach, ts.seed)
        ung, bo = _chen_theo_do_gap(C, k, dd, D, bat_dau, ts)
        if ts.chon_k == "nho_nhat" and not bo:
            return ung
        bo = np.array(bo, int) - 1
        tre_km = [_dem_tre_km(r, D, bat_dau, dd, ts) for r in ung]
        gia = sum(t for t, _ in tre_km) + q[bo][M[bo]].sum() + ts.lam * sum(x for _, x in tre_km)
        if tot is None or gia < tot - 1e-9:
            cum, tot, xau = ung, gia, 0
        else:
            xau += 1
            if xau >= 2:
                break
    return cum


# ---------------------------------------------------------------- một đợt, một khu

def chia_mot_dot(don: pd.DataFrame, shipper: list[str], t_w: float, t_sau: float, bat_dau: float, ts: ThamSoB,
                 phuong_an: str = "de_xuat", cot_p: str = "p_o") -> dict:
    """Chia đơn của một khu trong đợt bắt đầu lúc t_w (phút) cho các shipper đang ở trạm.

    don: order_id, lat, lng, t_nhan (phút), h (hạn giao, phút), so_lan_bi_doi, và cột p (cot_p).
    phuong_an: 'de_xuat' (Clarke–Wright có xét độ gấp), 'khong_do_gap' (Clarke–Wright nguyên bản), 'gmm', 'kmeans'
    (phân cụm rồi chèn theo độ gấp), 'xoay_vong'.
    Trả dict: chuyen (list KetQuaChuyen), dd (bảng điểm dừng đã chọn), doi (order_id dời đợt), trang_thai, du_phong (có
    chuyến phải xếp thứ tự bằng 2-opt vì OR-Tools lỗi hoặc hết giờ), k_w, giay.
    trang_thai: THIEU_NANG_LUC nếu có đơn phải dời (quá sức chứa, không đủ shipper hoặc vượt H); không dời đơn nào nhưng
    du_phong thì PHUONG_AN_DU_PHONG; còn lại OK.
    """
    if phuong_an not in PHUONG_AN:
        raise ValueError(f"phuong_an không hợp lệ: {phuong_an!r}; chọn một trong {PHUONG_AN}")
    t0 = time.perf_counter()
    xet_do_gap = phuong_an not in ("khong_do_gap", "xoay_vong")
    d = tinh_phat(don, t_w, t_sau, cot_p if xet_do_gap else None)
    dd_all = gop_diem_dung(d, ts.so_le, ts.Q)
    if not len(shipper) or not len(dd_all):
        return dict(chuyen=[], dd=dd_all.iloc[:0], doi=list(d["order_id"]), trang_thai="OK" if not len(dd_all)
                    else "THIEU_NANG_LUC", du_phong=False, k_w=0, giay=time.perf_counter() - t0)
    dd, du = chon_diem_dung(dd_all, len(shipper) * ts.Q, xet_do_gap)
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
            else:
                continue                # không shipper nào còn đủ chỗ: dời đợt
            nhom[j].append(i); tai[j] += q[i - 1]
            j = (j + 1) % len(shipper)
        cum = [c for c in nhom if c]
    elif phuong_an in ("gmm", "kmeans"):
        cum = _phan_cum_roi_chen(dd, D, bat_dau, ts, len(shipper), phuong_an)
    else:
        cum = _clarke_wright(dd, D, bat_dau, ts, len(shipper), xet_do_gap)

    chuyen, bo_all, du_phong = [], [], False
    for s, c in zip(shipper, cum):
        thu_tu, dp = xep_thu_tu(D, c, ts)
        du_phong |= dp
        # Bước 4: giữ thứ tự TSP, trừ khi thứ tự lúc xây tuyến cho ít đơn trễ hơn (cùng quy tắc cho mọi phương án)
        # [AI] Prompt: "Chuyến 2 điểm dừng cũng phải theo quy tắc này (trước đây chỉ xét từ 3 điểm, nên chuyến 2 điểm
        #              luôn đi điểm gần trước, kể cả khi điểm kia gấp hơn)."
        if len(c) > 1 and _dem_tre_km(c, D, bat_dau, dd, ts) < _dem_tre_km(thu_tu, D, bat_dau, dd, ts):
            thu_tu = list(c)
        thu_tu, bo = _bot_diem(thu_tu, D, bat_dau, dd, ts, xet_do_gap)
        bo_all += bo
        if thu_tu:
            gio, km, ve = thoi_gian_lo_trinh(thu_tu, D, bat_dau, ts)
            chuyen.append(KetQuaChuyen(s, thu_tu, gio, km, ve))
    da_giao = {i for c in chuyen for i in c.diem}
    doi = [o for l in du["don"] for o in l] + [o for i in nut if i not in da_giao for o in dd["don"].values[i - 1]]
    trang_thai = "THIEU_NANG_LUC" if doi else "PHUONG_AN_DU_PHONG" if du_phong else "OK"
    return dict(chuyen=chuyen, dd=dd, doi=doi, trang_thai=trang_thai, du_phong=du_phong, k_w=len(chuyen),
                giay=time.perf_counter() - t0)
