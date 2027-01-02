# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.6, 02/01/2027, người yêu cầu: TN).
# [AI] Prompt: "Viết ca kiểm thử cho bài toán B (src/dispatch.py) để đưa vào mục 3.5: giờ giao tính tay, gộp điểm dừng, thứ tự
#              ưu tiên, ví dụ Clarke–Wright tính tay, không ghép khi làm trễ đơn đang kịp hạn, các ràng buộc luôn đúng với cả 5
#              phương án, thiếu shipper, vượt năng lực, TSP so với vét cạn, OR-Tools lỗi, đường một chiều, tên phương án sai,
#              và các giới hạn còn tồn tại. Dữ liệu tự tạo, chọn số tròn để tính nhẩm được; mỗi ca in kết quả thực tế."
# [AI] Prompt (bổ sung, sau khi sửa src/dispatch.py): "B15, B16 không còn là giới hạn: bỏ dấu xfail, kiểm tra cả 5 phương án ở
#              B15 và đủ ba lý do phải dời đơn ở B16; B11 kiểm tra thêm khi vừa dùng dự phòng vừa phải dời đơn."
"""Ca kiểm thử bài toán B: điểm dừng, mức ưu tiên, Clarke–Wright, thứ tự giao, thiếu năng lực (mục 6.5, 6.6 của đặc tả).

Tốc độ 15 km/h nên 1 km đi mất 4 phút, mỗi điểm dừng mất 10 phút. Giờ tính bằng phút từ 00:00, đợt giao bắt đầu lúc 480
(08:00), đợt sau bắt đầu lúc 540 (09:00).
"""
import itertools
import threading

import numpy as np
import pandas as pd
import pytest

import src.dispatch as dp
from src.dispatch import PHUONG_AN, ThamSoB, chia_mot_dot, km_chim_bay, thoi_gian_lo_trinh

HUB = (10.8078, 106.6591)
KM_MOI_DO = 6371 * np.pi / 180


def tham_so(**k):
    return ThamSoB(**{**dict(Q=22, H=360, v=15, t_dv=10, hub=HUB), **k})


def bang_don(ds):
    """ds: (km về phía đông, km về phía bắc, hạn giao, p_o) của từng đơn; mã đơn là 0, 1, 2..."""
    return pd.DataFrame([dict(order_id=i, lat=HUB[0] + y / KM_MOI_DO, lng=HUB[1] + x / KM_MOI_DO / np.cos(np.radians(HUB[0])),
                              t_nhan=400 + i, h=h, so_lan_bi_doi=0, p_o=p) for i, (x, y, h, p) in enumerate(ds)])


def chay(ds, so_shipper, phuong_an="de_xuat", **k):
    """Chia một đợt. Trả (kết quả, danh sách mã đơn của từng chuyến theo thứ tự giao)."""
    kq = chia_mot_dot(bang_don(ds), [f"S{i + 1}" for i in range(so_shipper)], 480, 540, 480, tham_so(**k), phuong_an)
    return kq, [[o for i in c.diem for o in kq["dd"]["don"].values[i - 1]] for c in kq["chuyen"]]


def so_don_tre(kq):
    return sum(int(kq["dd"]["so_don"].values[i - 1]) for c in kq["chuyen"] for i, g in zip(c.diem, c.gio)
               if g > kq["dd"]["h_min"].values[i - 1])


def do_dai(D, thu_tu):
    return sum(D[a, b] for a, b in zip([0, *thu_tu], [*thu_tu, 0]))


def test_B01_gio_giao_khop_tinh_tay():
    """Hai điểm cùng hướng, cách trạm 3 km và 6 km, xuất phát 480: giao lúc 502 và 524, về trạm 548, đi 12 km."""
    D = np.array([[0, 3, 6], [3, 0, 3], [6, 3, 0]], float)
    gio, km, ve = thoi_gian_lo_trinh([1, 2], D, 480, tham_so())
    print("Thực tế:", gio.tolist(), "km", km, "về trạm", ve)
    assert gio.tolist() == [502, 524] and km == 12 and ve == 548


def test_B02_don_cung_toa_do_chi_dung_mot_lan():
    """Đơn 0 và 1 cùng toạ độ là một điểm dừng: giao cùng lúc 502, 10 phút dừng chỉ tính một lần nên đơn 2 giao lúc 524."""
    kq, chuyen = chay([(3, 0, 720, .2), (3, 0, 720, .2), (6, 0, 720, .2)], so_shipper=1)
    print("Thực tế:", chuyen, "giờ giao mỗi điểm", kq["chuyen"][0].gio.round(1).tolist())
    assert chuyen == [[0, 1, 2]] and kq["dd"]["so_don"].tolist() == [2, 1]
    assert kq["chuyen"][0].gio == pytest.approx([502, 524], abs=0.01)


def test_B03_thu_tu_uu_tien():
    """Ưu tiên: đơn trễ chắc nếu dời nhưng còn cứu được (2), đơn đã quá hạn (1), rồi p_o / số giờ còn lại giảm dần (4, 0, 3)."""
    don = bang_don([(1, 0, 900, .9), (0, 1, 470, .2), (-1, 0, 530, .2), (0, -1, 600, .2), (1, 1, 600, .6)])
    dd = dp.gop_diem_dung(dp.tinh_phat(don, 480, 540, "p_o"))
    lay, doi = dp.chon_diem_dung(dd, nang_luc=3, xet_do_gap=True)
    print("Thực tế: chọn", lay["don"].tolist(), "dời", doi["don"].tolist(), "phạt", dd["phat"].round(3).tolist())
    assert lay["don"].tolist() == [[2], [1], [4]] and doi["don"].tolist() == [[0], [3]]
    assert dd["phat"].tolist() == pytest.approx([.9 / 7, dp.M_LON, dp.M_LON, .2 / 2, .6 / 2])


def test_B04_clarke_wright_khop_vi_du_tinh_tay():
    """4 điểm cách trạm 10 km, 1 gần 2, 3 gần 4. Mức tiết kiệm: (1,2) = (3,4) = 18; (2,3) = (2,4) = 2; còn lại 0.
    Q = 2: ghép được 1–2 và 3–4. Q = 4: ghép tiếp thành một chuyến 42 km."""
    D = np.array([[0, 10, 10, 10, 10], [10, 0, 2, 20, 20], [10, 2, 0, 18, 18], [10, 20, 18, 0, 2], [10, 20, 18, 2, 0]], float)
    dd = pd.DataFrame(dict(so_don=1, h_min=9999, phat=0.0, t_nhan_min=range(4)))
    hai, mot = (dp._clarke_wright(dd, D, 480, tham_so(Q=Q), so_shipper=4, xet_do_gap=False) for Q in (2, 4))
    print("Thực tế: Q = 2:", hai, [do_dai(D, r) for r in hai], "km; Q = 4:", mot, [do_dai(D, r) for r in mot], "km")
    assert sorted(sorted(r) for r in hai) == [[1, 2], [3, 4]] and [do_dai(D, r) for r in hai] == [22, 22]
    assert len(mot) == 1 and do_dai(D, mot[0]) == 42


def test_B05_khong_ghep_khi_lam_tre_don_dang_kip_han():
    """Đi riêng thì cả hai đơn kịp hạn, đi chung thì đơn sau trễ 4 phút. Đề xuất giữ 2 chuyến, không trễ; Clarke–Wright nguyên
    bản ghép thành 1 chuyến, trễ 1 đơn."""
    ds = [(5, 0, 524, .2), (6, 0, 520, .2)]
    (dx, chuyen_dx), (nb, chuyen_nb) = chay(ds, 2), chay(ds, 2, "khong_do_gap")
    print("Thực tế: đề xuất", chuyen_dx, "trễ", so_don_tre(dx), "; nguyên bản", chuyen_nb, "trễ", so_don_tre(nb))
    assert len(chuyen_dx) == 2 and so_don_tre(dx) == 0
    assert len(chuyen_nb) == 1 and so_don_tre(nb) == 1


@pytest.mark.parametrize("phuong_an", PHUONG_AN)
def test_B06_rang_buoc_luon_dung(phuong_an):
    """40 đơn ngẫu nhiên (8 đơn trùng toạ độ), 4 shipper, Q = 8, H = 200 phút, 4 bộ dữ liệu: mỗi đơn được giao hoặc dời đúng
    một lần; chuyến không quá Q đơn, không quá H phút; mỗi shipper tối đa một chuyến. Riêng đề xuất: không đơn nào kịp hạn
    khi đi thẳng mà lại bị trễ."""
    so_chuyen = so_doi = 0
    for seed in range(4):
        rng = np.random.default_rng(seed)
        xy = rng.uniform(-6, 6, (32, 2))
        xy = np.vstack([xy, xy[:8]])
        kq, chuyen = chay([(x, y, h, p) for (x, y), h, p in zip(xy, rng.uniform(470, 900, 40), rng.uniform(0, 1, 40))], 4,
                          phuong_an, Q=8, H=200)
        assert sorted([o for c in chuyen for o in c] + kq["doi"]) == list(range(40))
        assert all(len(c) <= 8 for c in chuyen)
        assert all(c.ve_tram - 480 <= 200 + 1e-9 for c in kq["chuyen"])
        assert len({c.shipper for c in kq["chuyen"]}) == len(chuyen) <= 4
        so_chuyen, so_doi = so_chuyen + len(chuyen), so_doi + len(kq["doi"])
        if phuong_an == "de_xuat":
            dd = kq["dd"]
            di_thang = 480 + km_chim_bay(*HUB, dd["lat"].values, dd["lng"].values) * 4 + 10
            assert not any(di_thang[i - 1] <= dd["h_min"][i - 1] < g for c in kq["chuyen"] for i, g in zip(c.diem, c.gio))
    print(f"Thực tế ({phuong_an}): {so_chuyen} chuyến, {160 - so_doi} đơn giao, {so_doi} đơn dời, không vi phạm")


def test_B07_nhieu_chuyen_hon_shipper_thi_giu_chuyen_gap_nhat():
    """3 đơn ở 3 hướng, cách 20 km, không ghép được vì hạn giao; chỉ có 1 shipper: giao đơn có phạt lớn nhất, dời hai đơn kia."""
    kq, chuyen = chay([(20, 0, 600, .2), (0, 20, 600, .9), (-20, 0, 600, .5)], so_shipper=1)
    print("Thực tế: giao", chuyen, "dời", kq["doi"])
    assert chuyen == [[1]] and sorted(kq["doi"]) == [0, 2]


def test_B08_khong_co_shipper_hoac_khong_co_don():
    """Không shipper nào ở trạm: dời mọi đơn, THIEU_NANG_LUC. Không có đơn: OK, không có chuyến."""
    ds = [(1, 0, 600, .2), (2, 0, 600, .2)]
    kq, _ = chay(ds, so_shipper=0)
    trong = chia_mot_dot(bang_don(ds).iloc[:0], ["S1"], 480, 540, 480, tham_so())
    print("Thực tế:", kq["trang_thai"], "dời", kq["doi"], "; không có đơn:", trong["trang_thai"], "số chuyến", trong["k_w"])
    assert kq["trang_thai"] == "THIEU_NANG_LUC" and kq["doi"] == [0, 1] and kq["k_w"] == 0
    assert trong["trang_thai"] == "OK" and trong["doi"] == [] and trong["k_w"] == 0


def test_B09_vuot_nang_luc_thi_doi_don_it_gap():
    """5 đơn, 2 shipper, Q = 2: chỉ giao được 4 đơn, dời đơn có p_o thấp nhất, trạng thái THIEU_NANG_LUC."""
    kq, chuyen = chay([(1, 0, 720, .5), (1, 1, 720, .4), (0, 1, 720, .3), (-1, 1, 720, .2), (-1, 0, 720, .1)], 2, Q=2)
    print("Thực tế:", kq["trang_thai"], chuyen, "dời", kq["doi"])
    assert kq["trang_thai"] == "THIEU_NANG_LUC" and kq["doi"] == [4]
    assert sorted(len(c) for c in chuyen) == [2, 2]


def test_B10_thu_tu_giao_so_voi_vet_can():
    """20 chuyến ngẫu nhiên, mỗi chuyến 6 điểm: lộ trình OR-Tools không dài hơn lộ trình ngắn nhất trong 720 cách quá 1%."""
    rng = np.random.default_rng(0)
    ty_le = []
    for _ in range(20):
        xy = np.vstack([[0, 0], rng.uniform(-5, 5, (6, 2))])
        D = np.linalg.norm(xy[:, None] - xy[None], axis=2)
        thu_tu, du_phong = dp.xep_thu_tu(D, [1, 2, 3, 4, 5, 6], tham_so())
        assert sorted(thu_tu) == [1, 2, 3, 4, 5, 6] and not du_phong
        ty_le.append(do_dai(D, thu_tu) / min(do_dai(D, p) for p in itertools.permutations(range(1, 7))))
    print(f"Thực tế: {sum(r < 1.0001 for r in ty_le)}/20 chuyến bằng lộ trình ngắn nhất, dài hơn nhiều nhất {max(ty_le) - 1:.2%}")
    assert max(ty_le) <= 1.01


def test_B11_or_tools_loi_thi_dung_phuong_an_du_phong(monkeypatch):
    """OR-Tools báo lỗi: dùng láng giềng gần nhất + 2-opt, trạng thái PHUONG_AN_DU_PHONG, vẫn giao đủ đơn. Nếu cùng lúc phải dời
    đơn (Q = 3) thì trạng thái là THIEU_NANG_LUC, khoá du_phong vẫn cho biết đã dùng dự phòng."""
    def loi(*_):
        raise RuntimeError("OR-Tools lỗi")

    monkeypatch.setattr(dp, "_tsp_ortools", loi)
    ds = [(1, 0, 900, .2), (2, 1, 900, .2), (3, 0, 900, .2), (2, -1, 900, .2)]
    kq, chuyen = chay(ds, so_shipper=1)
    vuot, _ = chay(ds, so_shipper=1, Q=3)
    print("Thực tế:", kq["trang_thai"], chuyen, "; Q = 3:", vuot["trang_thai"], "dời", vuot["doi"], "dự phòng", vuot["du_phong"])
    assert kq["trang_thai"] == "PHUONG_AN_DU_PHONG" and sorted(chuyen[0]) == [0, 1, 2, 3] and kq["doi"] == []
    assert vuot["trang_thai"] == "THIEU_NANG_LUC" and len(vuot["doi"]) == 1 and kq["du_phong"] and vuot["du_phong"]


def test_B12_2opt_dung_duoc_khi_duong_mot_chieu():
    """Khoảng cách đi và về khác nhau (đường một chiều): 2-opt phải dừng. Trước đây bước này từng lặp vô hạn."""
    rng = np.random.default_rng(0)
    ket_qua = []
    luong = threading.Thread(target=lambda: ket_qua.extend(dp._tsp_2opt(rng.uniform(1, 10, (10, 10)), list(range(1, 10)))
                                                           for _ in range(30)), daemon=True)
    luong.start()
    luong.join(timeout=20)
    print("Thực tế: xong", len(ket_qua), "trên 30 ma trận không đối xứng")
    assert not luong.is_alive() and len(ket_qua) == 30
    assert all(sorted(t) == list(range(1, 10)) for t in ket_qua)


def test_B13_ten_phuong_an_sai_thi_bao_loi():
    """Gõ sai tên phương án: báo ValueError, không âm thầm chạy phương án khác."""
    with pytest.raises(ValueError, match="phuong_an không hợp lệ") as loi:
        chay([(1, 0, 600, .2)], 1, "clarke_wright")
    print("Thực tế:", loi.value)


def test_B14_giu_thu_tu_luc_ghep_neu_it_tre_hon():
    """Điểm gần (đơn 0) không gấp, điểm xa (đơn 1) gấp. Đi điểm gần trước thì đơn 1 trễ, nên phải giao đơn 1 trước."""
    kq, chuyen = chay([(2, 0, 900, .2), (0, 4, 510, .2)], so_shipper=1)
    print("Thực tế:", chuyen, "giờ giao", kq["chuyen"][0].gio.round(1).tolist(), "trễ", so_don_tre(kq))
    assert chuyen == [[1, 0]] and so_don_tre(kq) == 0


@pytest.mark.filterwarnings("ignore:Number of distinct clusters")     # K-means: hai điểm dừng ở cùng một chỗ
def test_B15_khong_chuyen_nao_qua_Q_don():
    """Q = 3, 2 shipper, cả 5 phương án. Bốn đơn cùng toạ độ: tách thành điểm dừng 3 đơn đến hạn sớm nhất (0, 2, 3) và điểm dừng
    1 đơn, đi 2 chuyến. Ba chỗ, mỗi chỗ 2 đơn: không shipper nào đủ sức chở hai chỗ nên giao 2 chỗ, dời chỗ thứ ba."""
    for pa in PHUONG_AN:
        kq, chuyen = chay([(1, 0, h, .2) for h in (800, 900, 820, 840)], 2, pa, Q=3)
        assert sorted(chuyen) == [[0, 2, 3], [1]] and kq["trang_thai"] == "OK"
        doi, ba_cho = chay([(x, 0, 900, .2) for x in (1, 1, 2, 2, 3, 3)], 2, pa, Q=3)
        assert [len(c) for c in ba_cho] == [2, 2] and len(doi["doi"]) == 2 and doi["trang_thai"] == "THIEU_NANG_LUC"
        print(f"Thực tế ({pa}): bốn đơn một chỗ {chuyen}; ba chỗ {ba_cho}, dời {doi['doi']}")


def test_B16_co_don_phai_doi_thi_bao_thieu_nang_luc():
    """Ba lý do phải dời đơn đều báo THIEU_NANG_LUC: 3 chuyến mà có 1 shipper (như B07); quá sức chứa (như B09); đi về quá H phút
    (đơn cách trạm 50 km, đi về 410 phút)."""
    cac = [chay([(20, 0, 600, .2), (0, 20, 600, .9), (-20, 0, 600, .5)], so_shipper=1)[0],
           chay([(1, 0, 720, .5), (1, 1, 720, .4), (0, 1, 720, .3)], so_shipper=1, Q=2)[0],
           chay([(1, 0, 900, .2), (50, 0, 900, .2)], so_shipper=2)[0]]
    print("Thực tế:", [(kq["trang_thai"], "dời", sorted(kq["doi"])) for kq in cac])
    assert [sorted(kq["doi"]) for kq in cac] == [[0, 2], [2], [1]]
    assert all(kq["trang_thai"] == "THIEU_NANG_LUC" for kq in cac)


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="Giới hạn: gộp theo ô làm tròn 4 chữ số, hai đơn sát nhau ở hai bên ranh giới ô không gộp")
def test_B17_gioi_han_hai_don_sat_nhau_khac_o_lam_tron():
    """Hai đơn cách nhau 2,2 m nhưng làm tròn ra hai toạ độ khác nhau: đáng ra là một điểm dừng."""
    don = bang_don([(0, 0, 600, .2)] * 2).assign(lat=[10.80004, 10.80006])
    dd = dp.gop_diem_dung(dp.tinh_phat(don, 480, 540, "p_o"))
    print("Thực tế:", len(dd), "điểm dừng")
    assert len(dd) == 1
