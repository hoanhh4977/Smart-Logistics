# [AI] ChatGPT, 18/12/2026, người yêu cầu: W2 (Nguyễn Quang Trung Kiên).
# [AI] Prompt: "tiếp"
# Kiểm thử đi kèm cùng yêu cầu tiếp tục khung chạy lại W2.
import json
import pandas as pd
import pytest

from src.replay import (doc_mau, chay_lai, tham_so_mau, lay_ket_qua,
                        kiem_tra, luu, KetQuaDot)


@pytest.fixture(scope="module")
def mau():
    d = doc_mau()
    p = tham_so_mau(d)
    return d, p, chay_lai(d, p)


def test_bao_toan(mau):
    d, _, bc = mau
    assert len(bc["dot"]) == 8
    ids = [i for k in bc["dot"] for t in k["phuong_an"] for i in t["don"]]
    assert len(ids) == len(set(ids))
    assert sorted(ids + bc["ton"] + bc["cho_dot_dau"] + bc["cach_ly"]) == sorted(
        d.loc[d.accept_time.dt.day >= 2, "order_id"])


def test_khong_giao_som(mau):
    d, _, bc = mau
    gio = d.set_index("order_id").accept_time
    for k in bc["dot"]:
        luc = pd.Timestamp("2000-" + k["ngay"]) + pd.Timedelta(hours=k["gio"])
        for t in k["phuong_an"]:
            assert all(gio[i] <= luc for i in t["don"])


def test_suc_chua_va_thoi_luong(mau):
    _, p, bc = mau
    for k in bc["dot"]:
        assert k["so_moi"] + k["ton_dau"] == k["so_giao"] + k["ton_cuoi"] + k["so_loai"]
        for t in k["phuong_an"]:
            assert t["so_don"] <= p["Q"] and t["gio_lam"] <= k["H_w"]


def test_ton_qua_dem_va_dem_so_lan(mau):
    _, _, bc = mau
    truoc = {}
    for k in bc["dot"]:
        assert k["ton_dau"] == len(truoc)
        moi = k["so_lan_bi_doi"]
        assert all(n == truoc.get(i, 0)+1 for i, n in moi.items())
        truoc = moi
    assert bc["dot"][4]["ton_dau"] == bc["dot"][3]["ton_cuoi"] > 0


def test_kb3_tai_lap(mau):
    d, p, _ = mau
    a = chay_lai(d, p, nghi=.2, seed=42)
    assert a == chay_lai(d, p, nghi=.2, seed=42)
    for k in a["dot"]:
        assert bool(k["shipper_nghi"]) == (k["gio"] >= 12)
        assert not set(k["shipper_nghi"]).intersection(t["shipper"] for t in k["phuong_an"])


def test_w1(mau):
    _, _, bc = mau
    assert set(lay_ket_qua(bc, "07-02", 1)) == set(KetQuaDot.__annotations__)
    with pytest.raises(KeyError):
        lay_ket_qua(bc, "07-02", 1, 99)


def test_nhat_ky(tmp_path, mau):
    _, _, bc = mau
    luu(bc, tmp_path)
    luu(bc, tmp_path)
    assert len((tmp_path / "dot.jsonl").read_text(encoding="utf8").splitlines()) == 8
    assert json.loads((tmp_path / "bao_cao.json").read_text(encoding="utf8"))["tong_hop"] == bc["tong_hop"]


def test_qua_gio_va_loi_gps(mau):
    d, p, _ = mau
    n = d[d.accept_time.dt.day == 2].head(2).copy()
    n.loc[n.index[0], ["lat","lng"]] = 0
    n.loc[n.index[0], "aoi_id"] = "KHONG_TAM"
    def cham(*args):
        raise TimeoutError
    bc = chay_lai(n, p, bo_giai=cham)
    assert bc["cach_ly"] == [n.iloc[0].order_id]
    assert {"THIEU_TOA_DO", "PHUONG_AN_DU_PHONG"} <= {e["trang_thai"] for e in bc["ngoai_le"]}


def test_sau_dot_cuoi(mau):
    d, p, _ = mau
    n = d.tail(1).copy()
    n["accept_time"] = pd.Timestamp("2000-07-03 19:01")
    assert chay_lai(n, p)["cho_dot_dau"] == n.order_id.tolist()


def test_tu_choi_trung():
    with pytest.raises(ValueError, match="trùng"):
        kiem_tra({"phuong_an": [], "don_doi_dot": [{"order_id":"x"}]*2}, ["x"], [], {})


def test_khong_dung_gio_giao_tuong_lai(mau):
    d, p, _ = mau
    n = d.copy()
    n.loc[n.accept_time.dt.day >= 2, "delivery_time"] = pd.NaT
    assert tham_so_mau(n) == p
