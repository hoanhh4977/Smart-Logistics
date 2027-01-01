# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.5, 01/01/2027, người yêu cầu: TN).
# [AI] Prompt: "Viết module bản đồ OSM theo mục 6.8 đặc tả: tải hoặc đọc đồ thị đường (osmnx), gắn điểm vào nút gần
#              nhất, tự cài Dijkstra và A* (heuristic là khoảng cách chim bay) bằng heapq có đếm số nút phải xét, lớp
#              KhoangCachDuong tính ma trận km theo đường thật có lưu đệm (Dijkstra một nguồn), dùng được làm ham_kc cho
#              bài toán B, và hàm dựng chuỗi nút / toạ độ của một lộ trình để vẽ trên bản đồ."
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

    Tính bằng Dijkstra nhiều nguồn của scipy (cài bằng C) trên ma trận thưa của đồ thị, lưu đệm theo cặp nút.
    Cặp không tới được thì dùng đường chim bay × rho_du_phong."""

    def __init__(self, G, rho_du_phong: float = 1.4, cat_m: float = 25000.0):
        import osmnx as ox
        from scipy.sparse import csr_matrix
        self.G, self._ox, self.rho, self.cat = G, ox, rho_du_phong, cat_m
        self._nut, self._cap = {}, {}
        ds = list(G.nodes)
        self._i = {u: k for k, u in enumerate(ds)}
        ke = _ke(G)
        r, c, w = [], [], []
        for u, lst in ke.items():
            for v, l in lst:
                r.append(self._i[u]); c.append(self._i[v]); w.append(max(l, 1e-3))
        self._csr = csr_matrix((w, (r, c)), shape=(len(ds), len(ds)))

    def nut(self, lat: np.ndarray, lng: np.ndarray) -> np.ndarray:
        lat, lng = np.atleast_1d(np.asarray(lat, float)), np.atleast_1d(np.asarray(lng, float))
        k = list(zip(np.round(lat, 6), np.round(lng, 6)))
        thieu = [i for i, x in enumerate(k) if x not in self._nut]
        if thieu:
            n = self._ox.distance.nearest_nodes(self.G, lng[thieu], lat[thieu])
            for i, v in zip(thieu, np.atleast_1d(n)):
                self._nut[k[i]] = v
        return np.array([self._nut[x] for x in k], dtype=object)

    def _dien(self, nguon: list, dich: list):
        """Tính và lưu đệm khoảng cách (mét) từ mỗi nút nguồn tới các nút đích còn thiếu."""
        from scipy.sparse.csgraph import dijkstra as sp_dijkstra
        can = sorted({u for u in nguon if any((u, v) not in self._cap for v in dich)}, key=str)
        if not can:
            return
        D = sp_dijkstra(self._csr, directed=True, indices=[self._i[u] for u in can], limit=self.cat)
        jd = [self._i[v] for v in dich]
        for a, u in enumerate(can):
            for v, j in zip(dich, jd):
                self._cap[(u, v)] = float(D[a, j])

    def __call__(self, lat, lng) -> np.ndarray:
        lat, lng = np.asarray(lat, float), np.asarray(lng, float)
        nut = list(self.nut(lat, lng))
        self._dien(nut, list(dict.fromkeys(nut)))
        n = len(nut)
        D = np.zeros((n, n))
        for i in range(n):
            for j in range(n):
                if i != j:
                    d = self._cap[(nut[i], nut[j])]
                    D[i, j] = d / 1000 if np.isfinite(d) else self.rho * _hav_m(lat[i], lng[i], lat[j], lng[j]) / 1000
        return D

    def cap(self, lat1, lng1, lat2, lng2) -> np.ndarray:
        """Khoảng cách đường thật (km) của từng cặp điểm (mảng cùng độ dài)."""
        a, b = list(self.nut(lat1, lng1)), list(self.nut(lat2, lng2))
        theo_nguon = {}
        for u, v in zip(a, b):
            theo_nguon.setdefault(u, []).append(v)
        for u, vs in theo_nguon.items():
            self._dien([u], list(dict.fromkeys(vs)))
        ra = np.empty(len(a))
        for i, (u, v) in enumerate(zip(a, b)):
            d = 0.0 if u == v else self._cap[(u, v)]
            ra[i] = d / 1000 if np.isfinite(d) else self.rho * _hav_m(lat1[i], lng1[i], lat2[i], lng2[i]) / 1000
        return ra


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
