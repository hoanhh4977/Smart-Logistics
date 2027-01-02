# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.6, 02/01/2027, người yêu cầu: TN).
# [AI] Prompt: "Viết ca kiểm thử cho bộ đánh giá và bộ chạy lại (src/replay.py) để đưa vào mục 3.5, kiểm tra cả trạng thái sau xử
#              lý: lịch các đợt, mỗi đơn giao đúng một lần, shipper chỉ đi chuyến mới khi đã về, đơn dời sang đợt sau, đơn tồn
#              sang ngày sau, giới hạn số shipper, giờ làm, shipper nghỉ giữa ngày, tính lại chuyến thật bằng tay, xếp lại thứ
#              tự giao, chỉ số, và giới hạn với AOI lạ. Dữ liệu tự tạo; mỗi ca in kết quả thực tế."
# [AI] Prompt (bổ sung, sau khi sửa src/replay.py): "C13 không còn là giới hạn: bỏ dấu xfail, dùng hai khu để kiểm tra đơn nhận
#              sau đợt cuối được đếm đúng khu, đúng ngày; C10 kiểm tra thêm tỷ lệ chuyến dùng dự phòng."
"""Ca kiểm thử bộ đánh giá và bộ chạy lại theo đợt (mục 6.5, 6.7, 7.1 của đặc tả).

Tốc độ 15 km/h nên 1 km đi mất 4 phút, mỗi điểm dừng mất 10 phút, không có khoảng chờ trước khi xuất phát (trừ C03, C08).
"""
import numpy as np
import pandas as pd
import pytest

from src.dispatch import ThamSoB
from src.replay import (CauHinh, ca_lam_that, chay_lai, tach_chuyen, tao_dot, tinh_lai_thuc_te, tong_hop, xep_lai_thuc_te)

HUB = (10.8078, 106.6591)
KM_MOI_DO = 6371 * np.pi / 180
NGAY = pd.Timestamp("2026-10-01")
DOT_GOC = ["08:00", "13:00"]


def cau_hinh(t_cho=0.0, **k):
    return CauHinh(ThamSoB(**{**dict(Q=8, H=240, v=15, t_dv=10, hub=HUB), **k}), DOT_GOC, {1: t_cho, 2: t_cho})


def bang_don(ds):
    """ds: (shipper thật, ngày thứ mấy, giờ nhận, giờ giao thật, km đông, km bắc, AOI). Giờ là số thập phân; hạn giao 4 giờ."""
    ngay = pd.to_datetime([NGAY + pd.Timedelta(days=x[1] - 1) for x in ds])
    don = pd.DataFrame(dict(order_id=range(len(ds)), courier_id=[x[0] for x in ds], aoi_id=[x[6] for x in ds],
                            lat=[HUB[0] + x[5] / KM_MOI_DO for x in ds],
                            lng=[HUB[1] + x[4] / KM_MOI_DO / np.cos(np.radians(HUB[0])) for x in ds], ngay=ngay,
                            t_nhan=ngay + pd.to_timedelta([x[2] for x in ds], unit="h"),
                            t_giao=ngay + pd.to_timedelta([x[3] for x in ds], unit="h"), p_o=0.2))
    don["han_giao"] = don["t_nhan"] + pd.Timedelta(hours=4)
    don["tre"] = (don["t_giao"] > don["han_giao"]).astype(int)
    return don


@pytest.fixture(scope="module")
def ba_ngay():
    """3 ngày, mỗi ngày 60 đơn nhận từ 07:00 đến 19:00 và 6 shipper; AOI T ở phía tây trạm, AOI D ở phía đông."""
    rng = np.random.default_rng(0)
    return bang_don([(f"S{k % 6 + 1}", n, nhan, nhan + 1, x, rng.uniform(-4, 4), "T" if x < 0 else "D")
                     for n in (1, 2, 3) for k, (nhan, x) in enumerate(zip(rng.uniform(7, 19, 60), rng.uniform(-5, 5, 60)))])


HAI_KHU = dict(gan_khu={"T": 0, "D": 1}, ty_le={0: 0.5, 1: 0.5})
MOT_KHU = dict(gan_khu={"T": 0, "D": 0}, ty_le={0: 1.0})
SAU_DOT_CUOI = bang_don([("S1", 1, 20.5, 21, 3, 0, "D"), ("S1", 2, 12.0, 13, 3, 0, "D")])    # đơn đầu nhận sau đợt 20:00


def nhat_ky_chuyen(nk, cfg):
    """Nhật ký các chuyến, thêm giờ bắt đầu đợt và giờ về trạm (phút từ 00:00 của ngày)."""
    ch = nk[nk["dot"] > 0].copy()
    gio_dot = [t for t, _ in tao_dot(DOT_GOC)]
    ch["di"] = [gio_dot[int(j) - 1] for j in ch["dot"]]
    ch["ve"] = ch["di"] + ch["gio_lam"] * 60
    return ch


def gio_giao(ra):
    return ra["t_giao_sim"].dt.round("s").dt.strftime("%d/%m %H:%M").tolist()


def test_C01_lich_cac_dot():
    """Đợt gốc 08:00 và 10:30, thêm đợt phụ mỗi 60 phút, kết thúc 12:00."""
    dot = tao_dot(["08:00", "10:30"], "12:00", 60)
    print("Thực tế:", [(f"{t // 60:02d}:{t % 60:02d}", w) for t, w in dot])
    assert dot == [(480, 1), (540, 1), (600, 1), (630, 2), (690, 2)]


def test_C02_moi_don_giao_mot_lan_va_shipper_khong_trung_gio(ba_ngay):
    """Luồng thường: mỗi đơn thuộc đúng một chuyến, giao sau khi đã về trạm; chuyến không quá Q đơn, không quá H phút; shipper
    chỉ đi chuyến mới khi đã về trạm."""
    cfg = cau_hinh()
    ra, nk = chay_lai(ba_ngay, cfg=cfg, **HAI_KHU)
    ch = nhat_ky_chuyen(nk, cfg)
    assert ra["order_id"].is_unique and ra["t_giao_sim"].notna().all()
    assert (ra.groupby("ma_chuyen").size() == ch.set_index("ma_chuyen")["so_don"]).all() and ch["so_don"].max() <= 8
    assert ch["gio_lam"].max() * 60 <= 240 + 1e-9
    di = pd.to_datetime(ra["ma_chuyen"].map(ch.set_index("ma_chuyen")["ngay"])) + pd.to_timedelta(
        ra["ma_chuyen"].map(ch.set_index("ma_chuyen")["di"]), unit="m")
    nhan = ba_ngay.set_index("order_id")["t_nhan"]
    assert (di.values >= ra["order_id"].map(nhan).values).all()
    for _, x in ch.sort_values("di").groupby(["ngay", "shipper"]):
        assert (x["di"].values[1:] >= x["ve"].values[:-1] - 1e-6).all()
    print(f"Thực tế: {len(ra)} đơn trong {len(ch)} chuyến, chuyến đông nhất {ch['so_don'].max()} đơn, dài nhất "
          f"{ch['gio_lam'].max() * 60:.0f} phút, không vi phạm")


def test_C03_don_bi_doi_duoc_giao_o_dot_sau():
    """1 shipper, Q = 1, khoảng chờ 5 phút, hai đơn cách trạm 3 km: đơn đầu giao 08:00 + 5 + 12 + 10 = 08:27, shipper về 08:39;
    đơn kia đi đợt 09:00, giao 09:27 và ghi 1 lần dời."""
    don = bang_don([("S1", 1, 7.0, 9, 3, 0, "D"), ("S1", 1, 7.5, 9, 3, 0.5, "D")])
    ra, nk = chay_lai(don, cfg=cau_hinh(Q=1, t_cho=5.0), **MOT_KHU)
    gio = gio_giao(ra)
    print("Thực tế: giờ giao", gio, "số lần dời", ra["so_lan_bi_doi"].tolist(), "đợt", nk.loc[nk["dot"] > 0, "dot"].tolist())
    assert gio == ["01/10 08:27", "01/10 09:27"] and ra["so_lan_bi_doi"].tolist() == [0, 1]
    assert nk.loc[nk["dot"] > 0, "dot"].tolist() == [1, 2]


def test_C04_don_ton_chuyen_sang_ngay_sau():
    """1 shipper, Q = 1, hai đơn nhận 19:30: đợt cuối (20:00) giao được một đơn, đơn kia còn tồn cuối ngày 1 và được giao lúc
    08:22 ngày 2; cuối ngày 2 không còn tồn. Đơn nhận 20:30, sau đợt cuối, cũng được giao lúc 08:22 ngày 2."""
    don = bang_don([("S1", 1, 19.5, 21, 3, 0, "D"), ("S1", 1, 19.5, 21, 3, 0.5, "D"), ("S1", 2, 12.0, 13, 3, 0, "D")])
    ra, nk = chay_lai(don, cfg=cau_hinh(Q=1), **MOT_KHU)
    ton = nk.loc[nk["dot"] == 0, "ton_cuoi_ngay"].tolist()
    print("Thực tế: tồn cuối ngày", ton, "giờ giao", gio_giao(ra))
    assert ton == [1, 0]
    assert gio_giao(ra) == ["01/10 20:22", "02/10 08:22", "02/10 12:22"]
    ra, _ = chay_lai(SAU_DOT_CUOI, cfg=cau_hinh(), **MOT_KHU)
    print("Thực tế: đơn nhận sau đợt cuối giao lúc", gio_giao(ra)[0])
    assert gio_giao(ra) == ["02/10 08:22", "02/10 12:22"]


def test_C05_gioi_han_so_shipper_va_lap_lai_duoc(ba_ngay):
    """Một ngày, 6 shipper. K = 3 (KB4): chỉ dùng 3 người. K = 1 nhưng có 2 khu: giữ 2 người để mỗi khu có 1. Cùng seed thì cùng
    kết quả."""
    mot_ngay = ba_ngay[ba_ngay["ngay"] == NGAY]
    chay = lambda K, seed=0: chay_lai(mot_ngay, cfg=cau_hinh(), K=K, seed=seed, **HAI_KHU)
    dung = {K: int(chay(K)[1].query("dot > 0")["shipper"].nunique()) for K in (None, 3, 1)}
    print("Thực tế: số shipper được dùng theo K", dung)
    assert dung[3] == 3 and dung[1] == 2 and dung[None] > 3
    pd.testing.assert_frame_equal(chay(3, seed=7)[0], chay(3, seed=7)[0])


def test_C06_chi_dieu_shipper_trong_gio_lam(ba_ngay):
    """Giờ làm của mọi shipper là 10:00–15:00: không chuyến nào xuất phát ngoài khoảng này."""
    cfg = cau_hinh()
    ca = {(n, f"S{s}"): (600.0, 900.0) for n in ba_ngay["ngay"].unique() for s in range(1, 7)}
    _, nk = chay_lai(ba_ngay, cfg=cfg, ca=ca, **HAI_KHU)
    di = nhat_ky_chuyen(nk, cfg)["di"]
    print(f"Thực tế: {len(di)} chuyến, sớm nhất {di.min() // 60:02d}:{di.min() % 60:02d}, muộn nhất {di.max() // 60:02d}:"
          f"{di.max() % 60:02d}")
    assert di.min() == 600 and di.max() <= 900


def test_C07_shipper_nghi_giua_ngay():
    """Hai đơn cách trạm 15 km ở hai hướng, hai shipper cùng đi lúc 11:00, dự kiến giao 12:10. Một người nghỉ lúc 12:00 (KB3): đơn
    của người đó quay lại hàng chờ. Người còn lại về trạm 13:10, đi tiếp đợt 14:00 và giao đơn đó lúc 15:10. Người nghỉ được
    chọn ngẫu nhiên nên thử 6 seed."""
    don = bang_don([("S1", 1, 10.5, 12, 15, 0, "D"), ("S2", 1, 10.5, 12, -15, 0, "D")])
    nguoi_con_lai = []
    for seed in range(6):
        ra, nk = chay_lai(don, cfg=cau_hinh(), nghi_giua_ngay=0.5, seed=seed, **MOT_KHU)
        nguoi_con_lai += list(ra["shipper"].unique())
        assert sorted(gio_giao(ra)) == ["01/10 12:10", "01/10 15:10"] and ra["xao_tron"].sum() == 1
        assert nk.loc[nk["dot"] > 0, "dot"].tolist() == [4, 4, 7]       # hai chuyến đợt 11:00, một chuyến đợt 14:00
    print("Thực tế: giờ giao", sorted(gio_giao(ra)), "; đơn phải chia lại", int(ra["xao_tron"].sum()),
          "; người giao cả hai đơn theo từng seed", nguoi_con_lai)
    assert len(nguoi_con_lai) == 6 and set(nguoi_con_lai) == {"S1", "S2"}


def test_C08_tach_chuyen_that_va_tinh_lai_bang_tay():
    """Nhận hàng 08:00, 08:06 rồi 10:00 là hai chuyến (cách nhau quá 30 phút). Khoảng chờ 5 phút. Chuyến 1 xuất phát 08:06, hai
    đơn cùng chỗ cách trạm 3 km: 08:06 + 5 + 12 + 10 = 08:33. Chuyến 2, cách 1 km: 10:00 + 5 + 4 + 10 = 10:19."""
    don = bang_don([("S1", 1, 8.0, 9.0, 3, 0, "D"), ("S1", 1, 8.1, 9.1, 3, 0, "D"), ("S1", 1, 10.0, 10.5, 1, 0, "D")])
    tr = tach_chuyen(don, HUB)
    r = tinh_lai_thuc_te(tr, v=15, t_dv=10, t_cho={1: 5.0, 2: 5.0}, bat_dau_goc=DOT_GOC, hub=HUB).sort_values("order_id")
    gio = r["t_tinh"].dt.round("s").dt.strftime("%H:%M").tolist()
    print("Thực tế: chuyến", r["chuyen"].tolist(), "giờ giao tính lại", gio, "km", round(float(r["km_chang"].sum()), 2))
    assert r["chuyen"].tolist() == [1, 1, 2] and gio == ["08:33", "08:33", "10:19"]
    assert r["km_chang"].sum() == pytest.approx(3 + 3 + 1 + 1, abs=1e-3)


def test_C09_xep_lai_thu_tu_giao_giu_nguyen_cach_chia_don():
    """Đối chứng 2b: chuyến thật giao các điểm 6, 2, 4 km (16 km). Xếp lại còn 12 km; shipper, chuyến và đơn không đổi."""
    don = bang_don([("S1", 1, 8.0, 9.0, 6, 0, "D"), ("S1", 1, 8.0, 9.5, 2, 0, "D"), ("S1", 1, 8.0, 10.0, 4, 0, "D")])
    tr = tach_chuyen(don, HUB)
    moi = xep_lai_thuc_te(tr, cau_hinh().ts)
    km = [float(tinh_lai_thuc_te(x, 15, 10, {1: 0.0, 2: 0.0}, DOT_GOC, HUB)["km_chang"].sum()) for x in (tr, moi)]
    print("Thực tế: thứ tự", tr["order_id"].tolist(), "->", moi["order_id"].tolist(), "km", [round(x, 2) for x in km])
    assert km == pytest.approx([16, 12], abs=1e-3)
    cot = ["order_id", "courier_id", "ngay", "chuyen", "xuat_phat"]
    pd.testing.assert_frame_equal(*(x[cot].sort_values("order_id").reset_index(drop=True) for x in (tr, moi)))


def test_C10_don_chua_giao_tinh_la_tre(monkeypatch):
    """4 đơn: 2 đúng hạn, 1 trễ 30 phút, 1 chưa giao: tỷ lệ trễ 50%, tổng giờ trễ 0,5, chưa giao 1. Chuyến xếp bằng phương án dự
    phòng trong lúc thiếu năng lực vẫn được đếm là dự phòng; chạy lại hai ngày với OR-Tools lỗi thì mọi chuyến đều được đếm."""
    han = NGAY + pd.Timedelta(hours=12)
    ra = pd.DataFrame(dict(order_id=range(4), ngay=NGAY, han_giao=han, xao_tron=False, t_giao_sim=[
        han - pd.Timedelta(hours=1), han, han + pd.Timedelta(minutes=30), pd.NaT]))
    nk = pd.DataFrame([dict(ngay=NGAY, dot=1, khu=0, shipper="S1", so_diem=3, so_don=3, km=6.0, gio_lam=1.0,
                            trang_thai="THIEU_NANG_LUC", du_phong=True, giay=0.0), dict(ngay=NGAY, dot=0, khu=0, ton_cuoi_ngay=1)])
    kq = tong_hop(ra, nk, H_phut=240)
    kq = {k: kq[k] for k in ["ty_le_tre", "tong_gio_tre", "chua_giao", "km_moi_don", "ton_cuoi_ngay_tb", "ty_le_du_phong"]}
    monkeypatch.setattr("src.dispatch._tsp_ortools", lambda *_: None)
    loi = tong_hop(*chay_lai(SAU_DOT_CUOI, cfg=cau_hinh(), **MOT_KHU), H_phut=240)["ty_le_du_phong"]
    print("Thực tế:", kq, "; OR-Tools lỗi: tỷ lệ chuyến dùng dự phòng", loi)
    assert list(kq.values()) == [0.5, 0.5, 1, 2, 1, 1] and loi == 1


def test_C11_gio_lam_suy_tu_du_lieu():
    """S1 nhận lần đầu 08:30 (trước đợt gốc thứ hai) coi như có mặt từ đầu ngày, ra ca ở lần giao cuối 15:00. S2 vào ca 14:00;
    đơn giao sang ngày sau không tính, nên ra ca ở lần nhận cuối 16:00."""
    don = bang_don([("S1", 1, 8.5, 15.0, 1, 0, "D"), ("S2", 1, 14.0, 15.5, 1, 0, "D"), ("S2", 1, 16.0, 30.0, 1, 0, "D")])
    ca = {s: v for (_, s), v in ca_lam_that(don, DOT_GOC).items()}
    print("Thực tế:", ca)
    assert ca == {"S1": (0.0, 900.0), "S2": (840.0, 960.0)}
    assert ca_lam_that(don, DOT_GOC, ra_ca=False)[NGAY, "S2"] == (840.0, 1440.0)


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="Giới hạn: chay_lai chưa gọi gan_khu_gan_nhat, đơn của AOI lạ không được giao và tính là trễ")
def test_C12_gioi_han_don_cua_aoi_la():
    """Đơn thuộc AOI chưa có trong bản đồ khu đáng ra được gán vào khu gần nhất (NGOAI_KHU) rồi giao như các đơn khác."""
    ra, _ = chay_lai(bang_don([("S1", 1, 7.0, 9, 3, 0, "D"), ("S1", 1, 7.5, 9, 3, 0.5, "AOI mới")]), cfg=cau_hinh(), **MOT_KHU)
    print("Thực tế: đã giao", ra["t_giao_sim"].notna().tolist())
    assert ra["t_giao_sim"].notna().all()


def test_C13_ton_cuoi_ngay_gom_don_nhan_sau_dot_cuoi():
    """Hai khu, mỗi khu một shipper; ngày 1 khu D có một đơn nhận 20:30, sau đợt cuối 20:00: tồn cuối ngày 1 của khu T là 0, khu
    D là 1; cuối ngày 2 cả hai khu không còn tồn."""
    don = bang_don([("S1", 1, 12.0, 13, -3, 0, "T"), ("S2", 1, 20.5, 21, 3, 0, "D"), ("S1", 2, 12.0, 13, -3, 0, "T"),
                    ("S2", 2, 12.0, 13, 3, 0, "D")])
    _, nk = chay_lai(don, cfg=cau_hinh(), **HAI_KHU)
    ton = nk.loc[nk["dot"] == 0, ["ngay", "khu", "ton_cuoi_ngay"]]
    print("Thực tế: tồn cuối ngày (ngày, khu T = 0 hoặc D = 1, số đơn)", [(n.day, z, int(t)) for n, z, t in ton.itertuples(index=False)])
    assert ton["khu"].tolist() == [0, 1, 0, 1] and ton["ton_cuoi_ngay"].tolist() == [0, 1, 0, 0]
