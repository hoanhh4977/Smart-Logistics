# [AI] ChatGPT, 18/12/2026, người yêu cầu: W2 (Nguyễn Quang Trung Kiên).
# [AI] Prompt: "làm xong hết tất cả thì mình bắt đầu làm xử lý ngoại lệ cho kịp deadline hôm nay nhé"
# Kiểm thử đi kèm cùng yêu cầu. Ca biên dùng đầu vào kiểm thử, hai ca CSV dùng dữ liệu thật.
import json
from pathlib import Path

import pandas as pd
import pytest

from src.ngoai_le import (
    chuan_bi_don, chon_theo_suc_chua, ghi_nhat_ky,
    giai_co_du_phong, thu_phan_vung,
)

DATA = Path(__file__).resolve().parents[1] / "data" / "sample"
TP = (31.2304, 121.4737)  # Mốc tham chiếu Thượng Hải để thử quy tắc 100 km.


def mau(**sua):
    d = dict(order_id="A", aoi_id="1", lat=31.2, lng=121.5, nguy_co_tre=0.2,
             khu=1, han_giao="2026-07-01 12:00", do_gap_gio=2, so_lan_bi_doi=0)
    return dict(d, **sua)


def test_khong_sua_nguon_va_giu_xac_suat_0():
    df = pd.DataFrame([mau(nguy_co_tre=0)])
    goc = df.copy()
    ok, loai, log = chuan_bi_don(df, {"1": 0}, {}, {}, {})
    assert ok.iloc[0].nguy_co_tre == 0 and ok.iloc[0].khu == 0
    assert loai.empty and not log
    pd.testing.assert_frame_equal(df, goc)


def test_thieu_toa_do_va_thieu_du_bao():
    ok, _, log = chuan_bi_don(pd.DataFrame([mau(lat=None, nguy_co_tre=float("nan"))]),
                             {"1": 2}, {}, {"1": TP}, {"1": 0.6})
    assert (ok.iloc[0].lat, ok.iloc[0].lng) == TP
    assert ok.iloc[0].nguy_co_tre == 0.6
    assert [e["trang_thai"] for e in log] == ["THIEU_TOA_DO", "OK"]


def test_thieu_lich_su():
    ok, loai, _ = chuan_bi_don(pd.DataFrame([mau(nguy_co_tre=None)]), {"1": 1}, {}, {}, {})
    assert ok.empty and loai.iloc[0].ly_do == "THIEU_CA_LICH_SU_CHO_XAC_MINH"


def test_aoi_moi():
    ok, _, log = chuan_bi_don(pd.DataFrame([mau()]), {}, {1: (32, 120), 2: TP}, {}, {})
    assert ok.iloc[0].khu == 2 and log[0]["trang_thai"] == "NGOAI_KHU"


def test_khong_co_tam():
    ok, loai, log = chuan_bi_don(pd.DataFrame([mau()]), {}, {1: (91, 2)}, {}, {})
    assert ok.empty and len(loai) == 1 and log[0]["trang_thai"] == "NGOAI_KHU"


def test_37_don_loi_thuc_te():
    df = pd.read_csv(DATA / "delivery_sh_toa_do_loi.csv")
    ok, loai, log = chuan_bi_don(df, {}, {}, {}, {}, tam_tp=TP)
    assert len(df) == len(loai) == len(log) == 37 and ok.empty
    assert all(e["trang_thai"] == "THIEU_TOA_DO" for e in log)


def test_1163_don_tram42_kiem_tra_toa_do():
    df = pd.read_csv(DATA / "delivery_sh_tram42_0701_0703.csv")
    # Chỉ kiểm tra tọa độ. Không nạp bản đồ khu, không tự tạo kết quả dự báo.
    _, _, log = chuan_bi_don(df, {}, {}, {}, {}, tam_tp=TP)
    assert len(df) == 1163 and all(e["trang_thai"] != "THIEU_TOA_DO" for e in log)


def test_uu_tien_va_doi_dot():
    df = pd.DataFrame([mau(), mau(order_id="B", han_giao="2026-07-01 09:00", do_gap_gio=-1)])
    status, chon, doi, log = chon_theo_suc_chua(df, ["S"], 1, "2026-07-01 11:00")
    assert status == "THIEU_NANG_LUC" and list(chon.order_id) == ["B"]
    assert doi[0]["order_id"] == "A" and log[0]["so_don_doi"] == 1


def test_khong_co_shipper():
    status, chon, doi, _ = chon_theo_suc_chua(pd.DataFrame([mau()]), [], 2, "2026-07-01 11:00")
    assert status == "THIEU_NANG_LUC" and chon.empty and len(doi) == 1


def test_vua_du_va_uu_tien_don_ton():
    df = pd.DataFrame([mau(), mau(order_id="B", so_lan_bi_doi=2)])
    status, chon, doi, _ = chon_theo_suc_chua(df, ["S"], 2, "2026-07-01 11:00")
    assert status == "OK" and not doi and list(chon.order_id) == ["B", "A"]


def test_timeout():
    def cham():
        raise TimeoutError
    du_phong = {"phuong_an": [{"shipper": "S", "don": ["A"]}], "trang_thai": "OK"}
    kq = giai_co_du_phong(cham, du_phong)
    assert kq["trang_thai"] == "PHUONG_AN_DU_PHONG"
    assert kq["phuong_an"] == du_phong["phuong_an"] and du_phong["trang_thai"] == "OK"


def test_khong_che_loi_lap_trinh():
    with pytest.raises(ZeroDivisionError):
        giai_co_du_phong(lambda: 1/0, {})


def test_k_nho_hon_z():
    assert thu_phan_vung(2, 3, lambda b: pytest.fail())[0] == "THIEU_NANG_LUC"


def test_noi_beta():
    code, _, beta, log = thu_phan_vung(3, 2, lambda b: {"gan": {}} if b >= .25 else None)
    assert code == "OK" and beta == .25 and len(log) == 2


def test_gioi_han_thu():
    code, _, beta, _ = thu_phan_vung(3, 2, lambda b: None, so_lan_noi=2)
    assert code == "THIEU_NANG_LUC" and beta == .25


def test_nhat_ky(tmp_path):
    tep = tmp_path / "logs" / "events.jsonl"
    for dot in [1, 2]:
        ghi_nhat_ky([{"trang_thai": "NGOAI_KHU"}], tram=42, ngay="07-01", dot=dot, tep=tep)
    assert [json.loads(s)["dot"] for s in tep.read_text(encoding="utf8").splitlines()] == [1, 2]
