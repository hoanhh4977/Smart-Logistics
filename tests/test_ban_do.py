# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.6, 02/01/2027, người yêu cầu: TN).
# [AI] Prompt: "Viết ca kiểm thử cho bản đồ đường (src/osm.py) để đưa vào mục 3.5, trên một mạng đường nhỏ tự tạo có đường một
#              chiều: Dijkstra và A* cho cùng độ dài và khớp networkx, A* xét ít nút hơn, không có đường đi, ma trận khoảng cách
#              khớp networkx kể cả khi gọi nhiều lần, và dùng được cho bài toán B. Mỗi ca in kết quả thực tế."
"""Ca kiểm thử bản đồ đường: Dijkstra, A*, ma trận khoảng cách (mục 6.8 của đặc tả). Không tải OpenStreetMap."""
import math

import networkx as nx
import numpy as np
import pandas as pd
import pytest

from src.dispatch import ThamSoB, chia_mot_dot
from src.osm import KhoangCachDuong, _hav_m, astar, dijkstra

CANH = 8           # lưới 8 x 8 giao lộ, cách nhau khoảng 500 m; mã nút là số nguyên như OpenStreetMap
BIET_LAP = 999     # nút chỉ có đường đi ra, không có đường đi tới


def ma_nut(hang, cot):
    return hang * CANH + cot


@pytest.fixture(scope="module")
def G():
    """Lưới đường: mỗi đoạn dài hơn đường chim bay 0–50%, khoảng 1/4 số đoạn là một chiều."""
    rng = np.random.default_rng(0)
    g = nx.MultiDiGraph()
    for i in range(CANH):
        for j in range(CANH):
            g.add_node(ma_nut(i, j), y=10.80 + i * 0.0045, x=106.65 + j * 0.0046)
    g.add_node(BIET_LAP, y=10.79, x=106.64)

    def dai(u, v):
        a, b = g.nodes[u], g.nodes[v]
        return _hav_m(a["y"], a["x"], b["y"], b["x"]) * rng.uniform(1.0, 1.5)

    for i in range(CANH):
        for j in range(CANH):
            for a, b in [(i + 1, j), (i, j + 1)]:
                if a < CANH and b < CANH:
                    u, v = ma_nut(i, j), ma_nut(a, b)
                    l = dai(u, v)
                    g.add_edge(u, v, length=l)
                    if rng.random() > 0.25:
                        g.add_edge(v, u, length=l)
    g.add_edge(ma_nut(0, 0), ma_nut(0, 1), length=9999.0)      # cạnh song song dài hơn: phải dùng cạnh ngắn
    g.add_edge(BIET_LAP, ma_nut(0, 0), length=dai(BIET_LAP, ma_nut(0, 0)))
    return g


def toa_do(G, nut):
    return [G.nodes[u]["y"] for u in nut], [G.nodes[u]["x"] for u in nut]


def test_M01_dijkstra_va_a_sao_khop_networkx(G):
    """Mọi cặp nút: Dijkstra, A* và networkx cho cùng độ dài; đường trả về đi được và dài đúng bằng số báo; A* xét ít nút hơn."""
    nut = [u for u in G if u != BIET_LAP]
    that = dict(nx.all_pairs_dijkstra_path_length(G, weight="length"))
    so_cap = xet_d = xet_a = 0
    for s in nut:
        for t in nut:
            (d1, p1, n1), (d2, p2, n2) = dijkstra(G, s, t), astar(G, s, t)
            dung = that[s].get(t, math.inf)
            assert d1 == pytest.approx(dung) and d2 == pytest.approx(dung)
            for p in (p1, p2):
                if p:
                    assert p[0] == s and p[-1] == t
                    assert sum(min(c["length"] for c in G[u][v].values()) for u, v in zip(p[:-1], p[1:])) == pytest.approx(dung)
            so_cap, xet_d, xet_a = so_cap + 1, xet_d + n1, xet_a + n2
    print(f"Thực tế: {so_cap} cặp khớp; A* xét {xet_a / xet_d:.0%} số nút của Dijkstra")
    assert xet_a < xet_d


def test_M02_khong_co_duong_di(G):
    """Không có đường tới nút biệt lập: Dijkstra và A* trả vô cực, đường rỗng; ma trận thay bằng đường chim bay × 1,4."""
    nut = [ma_nut(3, 3), BIET_LAP]
    d1, p1, _ = dijkstra(G, *nut)
    d2, p2, _ = astar(G, *nut)
    la, ln = toa_do(G, nut)
    km = KhoangCachDuong(G)(la, ln)[0, 1]
    chim_bay = _hav_m(la[0], ln[0], la[1], ln[1]) / 1000
    print(f"Thực tế: Dijkstra {d1} {p1}, A* {d2} {p2}; ma trận {km:.3f} km, chim bay {chim_bay:.3f} km")
    assert d1 == d2 == math.inf and p1 == p2 == []
    assert km == pytest.approx(1.4 * chim_bay)


def test_M03_ma_tran_khoang_cach_khop_networkx(G):
    """Ma trận 12 x 12 khớp networkx theo từng chiều. Gọi lại với điểm mới (dùng phần đã lưu) cho cùng kết quả như tính từ đầu."""
    nut = [int(u) for u in np.random.default_rng(1).choice(CANH * CANH, 12, replace=False)]
    la, ln = toa_do(G, nut)
    dan, tu_dau = KhoangCachDuong(G), KhoangCachDuong(G)
    dan(la[:5], ln[:5])
    D = dan(la, ln)
    dung = np.array([[nx.shortest_path_length(G, u, v, weight="length") / 1000 for v in nut] for u in nut])
    khac_chieu = int((np.abs(D - D.T) > 1e-6).sum() / 2)
    print(f"Thực tế: lệch lớn nhất {np.abs(D - dung).max() * 1000:.3f} m; {khac_chieu}/66 cặp có chiều đi khác chiều về")
    assert D == pytest.approx(dung, abs=1e-5) and D == pytest.approx(tu_dau(la, ln))
    assert khac_chieu > 0


def test_M04_bai_toan_B_dung_khoang_cach_duong(G):
    """Truyền ma trận đường thật vào bài toán B: km của chuyến bằng tổng các đoạn đường ngắn nhất theo đúng thứ tự giao."""
    nut, tram = [ma_nut(1, 6), ma_nut(2, 5), ma_nut(6, 2), ma_nut(5, 1), ma_nut(7, 7)], ma_nut(4, 4)
    la, ln = toa_do(G, nut)
    don = pd.DataFrame(dict(order_id=range(5), lat=la, lng=ln, t_nhan=470, h=900, so_lan_bi_doi=0, p_o=0.2))
    ts = ThamSoB(Q=3, H=360, v=15, t_dv=10, hub=(G.nodes[tram]["y"], G.nodes[tram]["x"]), ham_kc=KhoangCachDuong(G))
    kq = chia_mot_dot(don, ["S1", "S2"], 480, 540, 480, ts)
    assert kq["trang_thai"] == "OK" and kq["doi"] == [] and len(kq["chuyen"]) == 2
    for c in kq["chuyen"]:
        di = [tram] + [nut[kq["dd"]["don"][i - 1][0]] for i in c.diem] + [tram]
        km = sum(nx.shortest_path_length(G, u, v, weight="length") for u, v in zip(di[:-1], di[1:])) / 1000
        print("Thực tế:", di, f"{c.km:.3f} km, networkx {km:.3f} km")
        assert c.km == pytest.approx(km, abs=1e-5)
