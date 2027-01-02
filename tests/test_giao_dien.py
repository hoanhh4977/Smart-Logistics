# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.6, 02/01/2027, người yêu cầu: TN).
# [AI] Prompt: "Viết ca kiểm thử cho giao diện chia_don và tinh_gio_giao (src/interfaces.py) để đưa vào mục 3.5: luồng thường có
#              đối chiếu hai cách tính giờ giao, đơn thiếu toạ độ, đơn thiếu p_o. Dữ liệu tự tạo; mỗi ca in kết quả thực tế."
# [AI] Prompt (bổ sung, sau khi sửa src/dispatch.py): "Thêm ca OR-Tools lỗi trong lúc phải dời đơn: trạng thái THIEU_NANG_LUC,
#              cảnh báo vẫn nói đã dùng phương án dự phòng."
"""Ca kiểm thử giao diện chia_don, tinh_gio_giao: kết quả trả về và các ngoại lệ về dữ liệu (mục 5, 6.6 của đặc tả)."""
import numpy as np
import pandas as pd

import src.dispatch as dp
from src.dispatch import km_chim_bay
from src.interfaces import chia_don, tinh_gio_giao

T_W = pd.Timestamp("2026-10-01 08:00")
THAM_SO = dict(Q=8, H_w=6, v=15, t_dv=10, tram_lat=10.8078, tram_lng=106.6591, t_cho_phut=5, bat_dau_dot=T_W,
               bat_dau_dot_sau=T_W + pd.Timedelta(hours=1))


def bang_don(n, seed=0):
    rng = np.random.default_rng(seed)
    con_lai = rng.uniform(0.5, 4, n)
    return pd.DataFrame(dict(order_id=[f"D{i}" for i in range(n)], lat=10.8078 + rng.uniform(-.04, .04, n),
                             lng=106.6591 + rng.uniform(-.04, .04, n), han_giao=T_W + pd.to_timedelta(con_lai, unit="h"),
                             do_gap_gio=con_lai, nguy_co_tre=rng.uniform(0.05, 0.6, n), so_lan_bi_doi=0))


def test_G01_luong_thuong_va_doi_chieu_gio_giao():
    """24 đơn, 3 shipper: mỗi đơn nằm đúng một chỗ (một chuyến hoặc danh sách dời); số đơn trễ, km và giờ làm tính lại độc lập
    bằng tinh_gio_giao khớp với kết quả trả về; có đơn dời nên trạng thái là THIEU_NANG_LUC; bảng đơn đầu vào không bị sửa."""
    don = bang_don(24)
    goc = don.copy()
    kq = chia_don(khu=1, dot=2, don=don, shipper=["S1", "S2", "S3"], tham_so=THAM_SO)
    da_giao = [o for c in kq["phuong_an"] for o in c["don"]]
    assert sorted(da_giao + [x["order_id"] for x in kq["don_doi_dot"]]) == sorted(don["order_id"])

    toa_do, tre, km = don.set_index("order_id"), 0, 0.0
    for c in kq["phuong_an"]:
        gio = tinh_gio_giao(c["don"], T_W + pd.Timedelta(minutes=5), toa_do, THAM_SO)
        tre += int((gio > toa_do.loc[c["don"], "han_giao"]).sum())
        la = np.r_[10.8078, toa_do.loc[c["don"], "lat"], 10.8078]
        ln = np.r_[106.6591, toa_do.loc[c["don"], "lng"], 106.6591]
        chang = km_chim_bay(la[:-1], ln[:-1], la[1:], ln[1:])
        km += chang.sum()
        ve_tram = gio.iloc[-1] + pd.Timedelta(minutes=chang[-1] * 60 / 15)
        assert abs((ve_tram - T_W).total_seconds() / 3600 - c["gio_lam"]) < 0.006     # giờ làm tính cả 5 phút chờ
    print("Thực tế:", kq["trang_thai"], [(c["shipper"], c["so_don"], c["gio_lam"]) for c in kq["phuong_an"]], kq["chi_so"],
          f"; tính lại: trễ {tre}, {km:.2f} km; dời {len(kq['don_doi_dot'])} đơn")
    assert kq["chi_so"]["so_don_tre"] == tre > 0 and abs(kq["chi_so"]["tong_km"] - km) < 0.02
    assert (kq["ngay"], kq["dot"], kq["khu"]) == ("10-01", 2, 1)
    assert kq["don_doi_dot"] and kq["trang_thai"] == "THIEU_NANG_LUC" and kq["canh_bao"] == []
    pd.testing.assert_frame_equal(don, goc)


def test_G02_don_thieu_toa_do():
    """D1 thiếu toạ độ nhưng có tâm AOI: dùng tâm AOI. D2 thiếu cả hai: loại và ghi cảnh báo. Trạng thái THIEU_TOA_DO; bảng đơn
    đầu vào không bị sửa."""
    don = bang_don(3).assign(aoi_lat=[10.81, 10.82, np.nan], aoi_lng=[106.66, 106.67, np.nan])
    don.loc[[1, 2], ["lat", "lng"]] = np.nan
    goc = don.copy()
    kq = chia_don(0, 1, don, ["S1"], THAM_SO)
    print("Thực tế:", kq["trang_thai"], [c["don"] for c in kq["phuong_an"]], kq["canh_bao"])
    assert kq["trang_thai"] == "THIEU_TOA_DO"
    assert sorted(o for c in kq["phuong_an"] for o in c["don"]) == ["D0", "D1"]
    assert kq["canh_bao"] == ["loại 1 đơn thiếu toạ độ và thiếu tâm AOI"]
    pd.testing.assert_frame_equal(don, goc)


def test_G03_don_thieu_p_o():
    """10 đơn, 4 shipper, 5 đơn thiếu p_o: dùng hằng số 0,2 (tỷ lệ trễ chung của train), ghi cảnh báo, trạng thái vẫn OK, kết quả
    như khi điền sẵn 0,2."""
    don = bang_don(10, seed=3)
    don.loc[:4, "nguy_co_tre"] = np.nan
    shipper = ["S1", "S2", "S3", "S4"]
    kq = chia_don(0, 1, don, shipper, THAM_SO)
    dien_san = chia_don(0, 1, don.fillna({"nguy_co_tre": 0.2}), shipper, THAM_SO)
    print("Thực tế:", kq["trang_thai"], kq["canh_bao"])
    assert kq["trang_thai"] == "OK" and kq["canh_bao"] == ["5 đơn thiếu p_o, dùng tỷ lệ trễ lịch sử 0.2"]
    assert kq["phuong_an"] == dien_san["phuong_an"] and dien_san["canh_bao"] == []


def test_G04_or_tools_loi_trong_luc_phai_doi_don(monkeypatch):
    """6 đơn còn 12 giờ mới đến hạn, 1 shipper, Q = 4, OR-Tools không trả lời giải: giao 4 đơn, dời 2 đơn, trạng thái
    THIEU_NANG_LUC, cảnh báo nói đã dùng phương án dự phòng."""
    monkeypatch.setattr(dp, "_tsp_ortools", lambda *_: None)
    don = bang_don(6).assign(han_giao=T_W + pd.Timedelta(hours=12))
    kq = chia_don(0, 1, don, ["S1"], dict(THAM_SO, Q=4))
    print("Thực tế:", kq["trang_thai"], "giao", [c["so_don"] for c in kq["phuong_an"]], "dời", len(kq["don_doi_dot"]), kq["canh_bao"])
    assert kq["trang_thai"] == "THIEU_NANG_LUC" and [c["so_don"] for c in kq["phuong_an"]] == [4] and len(kq["don_doi_dot"]) == 2
    assert len(kq["canh_bao"]) == 1 and "2-opt" in kq["canh_bao"][0]
