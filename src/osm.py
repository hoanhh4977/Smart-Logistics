# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.5, 01/01/2027, người yêu cầu: TN).
# [AI] Prompt: "Viết module bản đồ OSM theo mục 6.8 đặc tả: tải hoặc đọc đồ thị đường (osmnx), gắn điểm vào nút gần
#              nhất, tự cài Dijkstra và A* (heuristic là khoảng cách chim bay) bằng heapq có đếm số nút phải xét, lớp
#              KhoangCachDuong tính ma trận km theo đường thật có lưu đệm (Dijkstra một nguồn), dùng được làm ham_kc cho
#              bài toán B, và hàm dựng chuỗi nút / toạ độ của một lộ trình để vẽ trên bản đồ."
# [AI] Cập nhật 02/01/2027 (Claude Code, mô hình Claude Opus 5.6, người yêu cầu: TN).
# [AI] Prompt: "Để notebook 11 chạy được cả 31 ngày test song song: KhoangCachDuong không giữ đồ thị networkx và chỉ dựng cây
#              tìm nút gần nhất một lần (cùng cách osmnx.nearest_nodes: BallTree, khoảng cách haversine); mỗi lần gọi
#              Dijkstra không quá 100 nút để bộ nhớ không phình. Kết quả phải giữ nguyên."
"""Bản đồ giả lập trên mạng đường OSM: Dijkstra, A*, khoảng cách đường thật (mục 6.8 của đặc tả)."""
from __future__ import annotations

import heapq
import math
from pathlib import Path

import networkx as nx
import numpy as np

BBOX = (106.575, 10.735, 106.725, 10.885)  # (tây, nam, đông, bắc): phủ 100% đơn của dữ liệu


def tai_do_thi(duong_dan: str | Path, bbox=BBOX, loai: str = "drive_service"):
    """Đọc đồ thị đã lưu (graphml); chưa có thì tải từ OpenStreetMap bằng osmnx rồi lưu."""
    import osmnx as ox
    duong_dan = Path(duong_dan)
    if duong_dan.exists():
        return ox.load_graphml(duong_dan)
    ox.settings.requests_timeout = 600
    ox.settings.overpass_url = "https://overpass.kumi.systems/api"  # máy chủ chính overpass-api.de hay quá tải
    G = ox.graph_from_bbox(bbox, network_type=loai, simplify=True)
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    ox.save_graphml(G, duong_dan)
    return G


def _hav_m(lat1, lng1, lat2, lng2):
    lat1, lng1, lat2, lng2 = map(math.radians, (lat1, lng1, lat2, lng2))
    a = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(min(1.0, a)))


def _ke(G):
    """Danh sách kề gọn: nút -> [(nút kề, độ dài nhỏ nhất của các cạnh song song, mét)]."""
    if "_ke" not in G.graph:
        ke = {}
        for u, v, d in G.edges(data=True):
            l = float(d.get("length", 0.0))
            m = ke.setdefault(u, {})
            if v not in m or l < m[v]:
                m[v] = l
        G.graph["_ke"] = {u: list(m.items()) for u, m in ke.items()}
    return G.graph["_ke"]


def dijkstra(G, s, t):
    """Trả (độ dài mét, đường đi dạng list nút, số nút đã xét). inf nếu không tới được."""
    ke = _ke(G)
    dist, truoc, da = {s: 0.0}, {}, set()
    hang = [(0.0, s)]
    while hang:
        d, u = heapq.heappop(hang)
        if u in da:
            continue
        da.add(u)
        if u == t:
            break
        for v, l in ke.get(u, ()):
            nd = d + l
            if nd < dist.get(v, math.inf):
                dist[v], truoc[v] = nd, u
                heapq.heappush(hang, (nd, v))
    return _ket_qua(dist, truoc, s, t, len(da))


def astar(G, s, t):
    """A* với heuristic là khoảng cách chim bay đến đích (không vượt khoảng cách thật, nên cho cùng kết quả Dijkstra)."""
    ke = _ke(G)
    ny, nx_ = G.nodes[t]["y"], G.nodes[t]["x"]
    h = lambda u: _hav_m(G.nodes[u]["y"], G.nodes[u]["x"], ny, nx_)
    dist, truoc, da = {s: 0.0}, {}, set()
    hang = [(h(s), 0.0, s)]
    while hang:
        _, d, u = heapq.heappop(hang)
        if u in da:
            continue
        da.add(u)
        if u == t:
            break
        for v, l in ke.get(u, ()):
            nd = d + l
            if nd < dist.get(v, math.inf):
                dist[v], truoc[v] = nd, u
                heapq.heappush(hang, (nd + h(v), nd, v))
    return _ket_qua(dist, truoc, s, t, len(da))


def _ket_qua(dist, truoc, s, t, so_xet):
    if t not in dist:
        return math.inf, [], so_xet
    p = [t]
    while p[-1] != s:
        p.append(truoc[p[-1]])
    return dist[t], p[::-1], so_xet


def dijkstra_mot_nguon(G, s, cat: float = 30000.0) -> dict:
    """Khoảng cách (mét) từ s tới mọi nút trong bán kính `cat` mét (một lần chạy cho cả hàng của ma trận)."""
    ke = _ke(G)
    dist, da = {s: 0.0}, set()
    hang = [(0.0, s)]
    while hang:
        d, u = heapq.heappop(hang)
        if u in da:
            continue
        da.add(u)
        for v, l in ke.get(u, ()):
            nd = d + l
            if nd <= cat and nd < dist.get(v, math.inf):
                dist[v] = nd
                heapq.heappush(hang, (nd, v))
    return dist


class KhoangCachDuong:
    """Khoảng cách đường thật (km) giữa các toạ độ, dùng làm ham_kc cho ThamSoB.

    Tính bằng Dijkstra của scipy (cài bằng C) trên ma trận thưa của đồ thị. Lưu đệm theo hàng: mỗi nút nguồn giữ
    khoảng cách tới mọi "nút đích đã gặp". Khi gặp nút mới chỉ cần 2 lần Dijkstra cho nút đó: xuôi (hàng mới) và
    ngược trên đồ thị đảo chiều (cột mới cho mọi hàng cũ), nên mỗi đợt chỉ tốn thời gian cho các điểm mới.
    Cặp không tới được thì dùng đường chim bay × rho_du_phong."""

    # [AI] Prompt: "KhoangCachDuong chạy quá chậm vì mỗi đợt có nút mới là Dijkstra lại từ mọi nút. Đổi lưu đệm sang
    #              theo hàng/cột: nút mới chỉ cần Dijkstra xuôi (hàng mới) và Dijkstra ngược trên đồ thị đảo chiều
    #              (thêm cột cho các hàng cũ). Giữ nguyên giao diện nut(), __call__(), cap()."
    LO = 100   # số nút nguồn tối đa của một lần gọi Dijkstra (mỗi nút cần một hàng dài bằng số nút của đồ thị)

    def __init__(self, G, rho_du_phong: float = 1.4, cat_m: float = 25000.0):
        from scipy.sparse import csr_matrix
        from sklearn.neighbors import BallTree
        self.rho, self.cat = rho_du_phong, cat_m
        self._nut = {}
        ds = list(G.nodes)
        self._ds = ds
        self._cay = BallTree(np.deg2rad([[G.nodes[u]["y"], G.nodes[u]["x"]] for u in ds]), metric="haversine")
        self._i = {u: k for k, u in enumerate(ds)}
        ke = _ke(G)
        r, c, w = [], [], []
        for u, lst in ke.items():
            for v, l in lst:
                r.append(self._i[u]); c.append(self._i[v]); w.append(max(l, 1e-3))
        self._csr = csr_matrix((w, (r, c)), shape=(len(ds), len(ds)))
        self._csr_nguoc = self._csr.T.tocsr()
        self._cot = {}      # nút đích -> vị trí cột
        self._hang = {}     # nút nguồn -> mảng khoảng cách (mét) tới các cột

    def nut(self, lat: np.ndarray, lng: np.ndarray) -> np.ndarray:
        lat, lng = np.atleast_1d(np.asarray(lat, float)), np.atleast_1d(np.asarray(lng, float))
        k = list(zip(np.round(lat, 6), np.round(lng, 6)))
        thieu = [i for i, x in enumerate(k) if x not in self._nut]
        if thieu:
            vi_tri = self._cay.query(np.deg2rad(np.c_[lat[thieu], lng[thieu]]), k=1, return_distance=False)[:, 0]
            for i, j in zip(thieu, vi_tri):
                self._nut[k[i]] = self._ds[j]
        return np.array([self._nut[x] for x in k], dtype=object)

    def _dien(self, nguon: list, dich: list):
        """Bảo đảm có khoảng cách từ mọi nút nguồn tới mọi nút đích."""
        from scipy.sparse.csgraph import dijkstra as sp_dijkstra
        def chay(csr, nut, lay):   # khoảng cách từ từng nút trong nut tới các vị trí lay, chạy theo lô
            return np.vstack([sp_dijkstra(csr, directed=True, indices=[self._i[u] for u in nut[k:k + self.LO]],
                                          limit=self.cat)[:, lay].astype(np.float32) for k in range(0, len(nut), self.LO)])
        cot_moi = [v for v in dict.fromkeys(dich) if v not in self._cot]
        if cot_moi and self._hang:
            # Dijkstra ngược từ các cột mới: khoảng cách từ mọi nút tới nút đích mới -> nối thêm vào các hàng cũ
            R = chay(self._csr_nguoc, cot_moi, [self._i[u] for u in self._hang])
            for a, u in enumerate(self._hang):
                self._hang[u] = np.concatenate([self._hang[u], R[:, a]])
        for v in cot_moi:
            self._cot[v] = len(self._cot)
        hang_moi = [u for u in dict.fromkeys(nguon) if u not in self._hang]
        if hang_moi:
            jd = np.empty(len(self._cot), dtype=int)
            for v, k in self._cot.items():
                jd[k] = self._i[v]
            D = chay(self._csr, hang_moi, jd)
            for a, u in enumerate(hang_moi):
                self._hang[u] = D[a]

    def _m(self, u, v) -> float:
        return 0.0 if u == v else float(self._hang[u][self._cot[v]])

    def __call__(self, lat, lng) -> np.ndarray:
        lat, lng = np.asarray(lat, float), np.asarray(lng, float)
        nut = list(self.nut(lat, lng))
        self._dien(nut, nut)
        cot = np.array([self._cot[v] for v in nut])
        M = np.vstack([self._hang[u][cot] for u in nut]).astype(float)
        M[np.equal.outer(cot, cot)] = 0.0   # cùng nút (kể cả đường chéo)
        xa = ~np.isfinite(M)
        if xa.any():
            ii, jj = np.nonzero(xa)
            M[ii, jj] = [self.rho * _hav_m(lat[i], lng[i], lat[j], lng[j]) for i, j in zip(ii, jj)]
        return M / 1000

    def cap(self, lat1, lng1, lat2, lng2) -> np.ndarray:
        """Khoảng cách đường thật (km) của từng cặp điểm (mảng cùng độ dài)."""
        a, b = list(self.nut(lat1, lng1)), list(self.nut(lat2, lng2))
        self._dien(a, b)
        ra = np.array([self._m(u, v) for u, v in zip(a, b)])
        xa = ~np.isfinite(ra)
        if xa.any():
            l1, g1, l2, g2 = (np.asarray(x, float) for x in (lat1, lng1, lat2, lng2))
            ra[xa] = [self.rho * _hav_m(l1[i], g1[i], l2[i], g2[i]) for i in np.nonzero(xa)[0]]
        return ra / 1000


def duong_di_lo_trinh(G, kc: KhoangCachDuong, diem: list[tuple[float, float]], hub: tuple[float, float]):
    """Chuỗi toạ độ (lat, lng) theo đường phố của chuyến trạm -> các điểm -> trạm (A* giữa từng cặp nút liên tiếp)."""
    toa = [hub] + list(diem) + [hub]
    nut = kc.nut(np.array([p[0] for p in toa]), np.array([p[1] for p in toa]))
    chuoi, nut_all = [], []
    for u, v in zip(nut[:-1], nut[1:]):
        _, p, _ = astar(G, u, v)
        if not p:
            p = [u, v]
        nut_all += p if not nut_all else p[1:]
    for u in nut_all:
        chuoi.append((G.nodes[u]["y"], G.nodes[u]["x"]))
    return nut_all, chuoi
