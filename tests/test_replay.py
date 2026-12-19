# [AI] Code do AI sinh (ChatGPT, 18/12/2026, người yêu cầu: W2 – Nguyễn Quang Trung Kiên).
# [AI] Prompt: "đây là nhận xét mà nhóm trưởng tôi đưa ra hãy sửa theo yêu cầu"
import json

import pandas as pd
import pytest

from src.replay import (
    CauHinh,
    KetQuaDot,
    chay_lai,
    doc_mau,
    kiem_tra,
    lay_ket_qua,
    luu,
    tham_so_mau,
)


# [AI] Prompt: "Tạo fixture dùng chung dữ liệu, tham số và kết quả mặc định trạm 42."
@pytest.fixture(scope="module")
def mau():
    du_lieu = doc_mau()
    tham_so = tham_so_mau(du_lieu)
    return du_lieu, tham_so, chay_lai(du_lieu, tham_so)


# [AI] Prompt: "Kiểm tra không mất hoặc giao trùng đơn trong 8 đợt."
def test_bao_toan(mau):
    du_lieu, _, bao_cao = mau
    assert len(bao_cao["dot"]) == 8
    ids = [
        ma_don
        for dot_giao in bao_cao["dot"]
        for tuyen in dot_giao["phuong_an"]
        for ma_don in tuyen["don"]
    ]
    assert len(ids) == len(set(ids))
    assert sorted(ids + bao_cao["ton"] + bao_cao["cho_dot_dau"] + bao_cao["cach_ly"]) == sorted(
        du_lieu.loc[du_lieu.accept_time.dt.day >= 2, "order_id"]
    )


# [AI] Prompt: "Kiểm tra giờ xuất phát không sớm hơn lúc nhận đơn."
def test_khong_giao_som(mau):
    du_lieu, _, bao_cao = mau
    gio = du_lieu.set_index("order_id").accept_time
    for dot_giao in bao_cao["dot"]:
        luc = pd.Timestamp("2000-" + dot_giao["ngay"]) + pd.Timedelta(hours=dot_giao["gio"])
        for tuyen in dot_giao["phuong_an"]:
            assert all(gio[ma_don] <= luc for ma_don in tuyen["don"])


# [AI] Prompt: "Kiểm tra cân bằng đơn từng đợt và giới hạn Q, H_w."
def test_suc_chua_va_thoi_luong(mau):
    _, tham_so, bao_cao = mau
    for dot_giao in bao_cao["dot"]:
        assert (
            dot_giao["so_moi"] + dot_giao["ton_dau"]
            == dot_giao["so_giao"] + dot_giao["ton_cuoi"] + dot_giao["so_loai"]
        )
        for tuyen in dot_giao["phuong_an"]:
            assert tuyen["so_don"] <= tham_so["Q"] and tuyen["gio_lam"] <= dot_giao["H_w"]


# [AI] Prompt: "Giảm Q riêng trong kiểm thử để xác nhận tồn qua đêm và số lần dời."
def test_ton_qua_dem_va_dem_so_lan(mau):
    du_lieu, tham_so, _ = mau
    # Cố ý giảm Q để tạo tồn qua đêm ngay cả khi cấu hình thường giao hết.
    bao_cao = chay_lai(du_lieu, dict(tham_so, Q=4))
    truoc = {}
    for dot_giao in bao_cao["dot"]:
        assert dot_giao["ton_dau"] == len(truoc)
        moi = dot_giao["so_lan_bi_doi"]
        assert all(gia_tri == truoc.get(ma_don, 0) + 1 for ma_don, gia_tri in moi.items())
        truoc = moi
    assert bao_cao["dot"][4]["ton_dau"] == bao_cao["dot"][3]["ton_cuoi"] > 0


# [AI] Prompt: "Kiểm tra KB3 tái lập theo seed và không gán đơn cho shipper nghỉ."
def test_kb3_tai_lap(mau):
    du_lieu, tham_so, _ = mau
    lan_dau = chay_lai(du_lieu, tham_so, nghi=0.2, seed=42)
    assert lan_dau == chay_lai(du_lieu, tham_so, nghi=0.2, seed=42)
    for dot_giao in lan_dau["dot"]:
        assert bool(dot_giao["shipper_nghi"]) == (dot_giao["gio"] >= 12)
        assert not set(dot_giao["shipper_nghi"]).intersection(
            tuyen["shipper"] for tuyen in dot_giao["phuong_an"]
        )


# [AI] Prompt: "Đối chiếu đầu ra W1 với KetQuaDot và kiểm tra khu không tồn tại."
def test_w1(mau):
    _, _, bao_cao = mau
    assert set(lay_ket_qua(bao_cao, "07-02", 1)) == set(KetQuaDot.__annotations__)
    with pytest.raises(KeyError):
        lay_ket_qua(bao_cao, "07-02", 1, 99)


# [AI] Prompt: "Ghi cùng một kịch bản hai lần và kiểm tra không nhân đôi nhật ký."
def test_nhat_ky(tmp_path, mau):
    _, _, bao_cao = mau
    luu(bao_cao, tmp_path)
    luu(bao_cao, tmp_path)
    assert len((tmp_path / "dot.jsonl").read_text(encoding="utf8").splitlines()) == 8
    assert (
        json.loads((tmp_path / "bao_cao.json").read_text(encoding="utf8"))["tong_hop"]
        == bao_cao["tong_hop"]
    )


# [AI] Prompt: "Kết hợp dữ liệu tọa độ lỗi và bộ giải hết giờ trong cùng lần chạy."
def test_qua_gio_va_loi_gps(mau):
    du_lieu, tham_so, _ = mau
    gia_tri = du_lieu[du_lieu.accept_time.dt.day == 2].head(2).copy()
    gia_tri.loc[gia_tri.index[0], ["lat", "lng"]] = 0
    gia_tri.loc[gia_tri.index[0], "aoi_id"] = "KHONG_TAM"

    # [AI] Prompt: "Tạo bộ giải thử luôn báo hết giờ."
    def cham(*args):
        raise TimeoutError

    bao_cao = chay_lai(gia_tri, tham_so, bo_giai=cham)
    assert bao_cao["cach_ly"] == [gia_tri.iloc[0].order_id]
    assert {"THIEU_TOA_DO", "PHUONG_AN_DU_PHONG"} <= {
        su_kien["trang_thai"] for su_kien in bao_cao["ngoai_le"]
    }


# [AI] Prompt: "Kiểm tra đơn về sau đợt cuối được giữ lại chờ."
def test_sau_dot_cuoi(mau):
    du_lieu, tham_so, _ = mau
    gia_tri = du_lieu.tail(1).copy()
    gia_tri["accept_time"] = pd.Timestamp("2000-07-03 19:01")
    assert chay_lai(gia_tri, tham_so)["cho_dot_dau"] == gia_tri.order_id.tolist()


# [AI] Prompt: "Từ chối khi cùng mã đơn xuất hiện hai lần."
def test_tu_choi_trung():
    with pytest.raises(ValueError, match="trùng"):
        kiem_tra({"phuong_an": [], "don_doi_dot": [{"order_id": "x"}] * 2}, ["x"], [], {})


# [AI] Prompt: "Xóa giờ giao tương lai và xác nhận tham số lịch sử không đổi."
def test_khong_dung_gio_giao_tuong_lai(mau):
    du_lieu, tham_so, _ = mau
    gia_tri = du_lieu.copy()
    gia_tri.loc[gia_tri.accept_time.dt.day >= 2, "delivery_time"] = pd.NaT
    assert tham_so_mau(gia_tri) == tham_so


# [AI] Prompt: "Kiểm tra bộ tham số tạm và xác nhận mẫu 776 đơn không còn tồn cuối kỳ."
def test_mac_dinh_khong_ton(mau):
    _, tham_so, bao_cao = mau
    assert (tham_so["v"], tham_so["t_dv"], tham_so["Q"]) == (15, 0.05, 23)
    tong = bao_cao["tong_hop"]
    assert tong["dau_vao"] == tong["da_giao"] == 776
    assert tong["ton"] == 0


# [AI] Prompt: "Kiểm thử cấu hình sai, bao gồm tốc độ cũ 1,7 km/h."
@pytest.mark.parametrize(
    "sai",
    [
        {"v": 1.7},
        {"v": 41},
        {"v": float("nan")},
        {"t_dv": 0},
        {"Q": 0},
        {"gio": (12, 9)},
        {"tam_tp": (91, 0)},
    ],
)
def test_tham_so_sai(sai):
    with pytest.raises(ValueError):
        CauHinh(**sai)


# [AI] Prompt: "Kiểm tra đúng hai biên tốc độ 5 và 40 km/h."
@pytest.mark.parametrize("v", [5, 40])
def test_bien_v(v):
    assert CauHinh(v=v).v == v


# [AI] Prompt: "Đổi mã trạm, giờ và tâm để kiểm tra không còn gắn cứng trong vòng lặp."
def test_cau_hinh_tram_va_lich(mau):
    du_lieu, _, _ = mau
    du_lieu = du_lieu.assign(region_id="88")
    cau_hinh = CauHinh(tram="88", gio=(10, 18), tam_tp=(31.2, 121.5))
    bao_cao = chay_lai(du_lieu, tham_so_mau(du_lieu, cau_hinh))
    assert [dot_giao["gio"] for dot_giao in bao_cao["dot"]] == [10, 18, 10, 18]
    assert all(dot_giao["tram"] == "88" for dot_giao in bao_cao["dot"])
    assert bao_cao["cau_hinh"]["tam_tp"] == cau_hinh.tam_tp


# [AI] Prompt: "Kiểm tra lại tốc độ khi tham số bị sửa trực tiếp trước lúc chạy."
def test_tu_choi_ghi_de_v(mau):
    du_lieu, tham_so, _ = mau
    with pytest.raises(ValueError, match="km/h"):
        chay_lai(du_lieu, dict(tham_so, v=1.7))
