# [AI] Code do AI sinh (ChatGPT, 18/12/2026, người yêu cầu: W2 – Nguyễn Quang Trung Kiên).
# [AI] Prompt: "Giờ xuất phát mỗi đợt = bat_dau + t_cho_phut của đợt đó. Không dùng t_cb_phut nữa.
#              Thêm lựa chọn --phuong-an tiet_kiem (Clarke–Wright)."
import json

import pandas as pd
import pytest

from src.lich_dot import doc_lich
from src.replay import chay_lai, doc_mau, tham_so_mau
from src.tiet_kiem import chia_tiet_kiem, ghep_tuyen


# [AI] Prompt: "Dùng lịch giả lập có phút lẻ, âm và tham số cũ để kiểm thử độc lập."
@pytest.fixture
def tram():
    return {
        "hub_lat": 31,
        "hub_lng": 121,
        "Q": 5,
        "v_kmh": 14,
        "t_dv_phut": 6,
        "t_cb_phut": 999,
        "dot": [
            {"dot": 1, "bat_dau": "08:00", "ket_thuc": "10:00", "t_cho_phut": 7.6},
            {"dot": 2, "bat_dau": "10:00", "ket_thuc": "21:00", "t_cho_phut": -1.4},
        ],
    }


# [AI] Prompt: "Kiểm tra giờ đi theo từng đợt và giới hạn giờ về khi hai đợt chồng nhau."
def test_lich(tmp_path, tram):
    tep = tmp_path / "mau.json"
    tep.write_text(json.dumps({"tram": {"42": tram}}))
    cau_hinh = doc_lich(tep, 42)
    assert cau_hinh["lich"] == [[28800, 29256, 35916], [36000, 35916, 75600]]
    assert cau_hinh["t_dv"] == pytest.approx(0.1)
    del tram["t_cb_phut"]
    tep.write_text(json.dumps({"tram": {"42": tram}}))
    assert doc_lich(tep, 42) == cau_hinh
    with pytest.raises(ValueError):
        doc_lich(tep, 123)


# [AI] Prompt: "Báo lỗi nếu thiếu thời gian chờ hoặc lịch không còn thời gian giao."
@pytest.mark.parametrize("cho", [None, 120, float("nan")])
def test_lich_loi(tmp_path, tram, cho):
    tep = tmp_path / "mau.json"
    tram["dot"][0]["t_cho_phut"] = cho
    tep.write_text(json.dumps({"tram": {"42": tram}}))
    with pytest.raises(ValueError):
        doc_lich(tep, 42)


# [AI] Prompt: "Kiểm tra ghép cặp tiết kiệm nhất, sức chứa, và thời gian cả lượt về."
def test_ghep():
    diem = [(0, 0.01), (0, 0.02), (0, 0.03)]
    assert ghep_tuyen(diem, (0, 0), 2, 10, 0.1, 2) == [[0], [1, 2]]
    assert ghep_tuyen(diem, (0, 0), 3, 10, 0.1, 0.25) == []
    assert len(ghep_tuyen(diem, (0, 0), 3, 10, 0.1, 2)) == 1


# [AI] Prompt: "Kiểm tra dời đơn khi hai hướng không thể ghép, tính trễ khi phục vụ xong."
def test_doi():
    don = pd.DataFrame(
        [
            {
                "order_id": str(i),
                "khu": 1,
                "lat": 0,
                "lng": x,
                "han_giao": "2000-07-02 09:00",
                "do_gap_gio": 0.2,
                "nguy_co_tre": 0.4,
            }
            for i, x in enumerate([0.01, -0.01])
        ]
    )
    tham_so = {
        "tram": "42",
        "ngay": "07-02",
        "Q": 2,
        "bat_dau_dot_sau": "2000-07-02 10:00",
        "tram_lat": 0,
        "tram_lng": 0,
        "v": 10,
        "t_dv": 0.1,
        "H_w": 0.4,
    }
    kq = chia_tiet_kiem(1, 1, don, ["a"], tham_so)
    assert kq["phuong_an"][0]["don"] == ["0"]
    assert kq["don_doi_dot"][0]["order_id"] == "1"
    assert kq["chi_so"]["so_don_tre"] == 1


# [AI] Prompt: "Đơn đúng giờ được nhận, đơn sau giây chốt cuối kỳ phải chờ."
def test_moc(tmp_path, tram):
    tep = tmp_path / "mau.json"
    tep.write_text(json.dumps({"tram": {"42": tram}}))
    du_lieu = doc_mau()
    tham_so = tham_so_mau(du_lieu)
    tham_so.update(doc_lich(tep, 42))
    mau = du_lieu.iloc[:2].copy()
    mau["accept_time"] = pd.to_datetime(["2000-07-03 09:58:36", "2000-07-03 09:58:37"])
    mau["han_giao"] = mau.accept_time + pd.Timedelta(hours=3)
    kq = chay_lai(mau, tham_so, phuong_an="tiet_kiem")
    assert kq["dot"][-1]["gio_xuat_phat"] == "09:58:36"
    assert kq["dot"][-1]["so_moi"] == 1
    assert kq["cho_dot_dau"] == [mau.iloc[1].order_id]
