# ChatGPT, 02/01/2027, người yêu cầu: W2 – Nguyễn Quang Trung Kiên.
# [AI] Prompt (diễn giải): "Kiểm thử khung W2 với dữ liệu tự tạo và kiểm tra giới hạn thời gian mỗi chuyến."
"""Kiểm thử W2 Tân Bình. Không cần tệp ngoài cho các ca tổng hợp."""

import json
from unittest.mock import Mock

import pandas as pd
import pytest

from src.lich_dot import DATA, doc_du_lieu, tao_lich
from src.replay import (
    chay_lai_khung as chay_lai,
    chia_nguoi,
    kiem_tra,
    lay_ket_qua,
    luu,
)
from src.tiet_kiem import ghep_tuyen


# [AI] Prompt: "Tạo trạm TB thử với hai khu, giờ đi lẻ và thời gian phục vụ 6 phút."
@pytest.fixture
def cfg():
    p = {
        "Q": 2,
        "v_kmh": 15,
        "t_dv_phut": 6,
        "t_cb_phut": 999,
        "dot": [
            {
                "dot": 1,
                "bat_dau": "08:00",
                "ket_thuc": "13:00",
                "H_w": 5,
                "t_cho_phut": 7.6,
            },
            {
                "dot": 2,
                "bat_dau": "13:00",
                "ket_thuc": "21:00",
                "H_w": 8,
                "t_cho_phut": 0,
            },
        ],
    }
    hub = (10.8, 106.66)
    return {
        "tram": "TB",
        "tap": "test",
        "hub": hub,
        "tam": {0: hub, 1: (10.8, 106.7)},
        "ty_le": {0: 0.51, 1: 0.49},
        "gan": {"A": 0, "B": 1},
        "tam_aoi": {"A": hub},
        "lich_su": {"A": 0.2},
        "ty_le_tram": 0.3,
        "lich": tao_lich({"R01": p}),
    }


# [AI] Prompt: "Sinh đơn cùng ngày có mã người giao và hạn nhận cộng bốn giờ."
def mau(*gio):
    nhan = pd.to_datetime(["2000-10-" + t for t in gio])
    return pd.DataFrame(
        {
            "order_id": [str(i) for i in range(len(gio))],
            "tram": "TB",
            "khu_goc": "R01",
            "courier_id": [str(i % 2) for i in range(len(gio))],
            "aoi_id": "A",
            "lat": 10.8,
            "lng": 106.66,
            "t_nhan": nhan,
            "ngay": nhan.normalize(),
            "han_giao": nhan + pd.Timedelta(hours=4),
        }
    )


# [AI] Prompt: "Một điểm trùng GPS phục vụ một lần và tính trễ riêng ở biên 4 giờ."
@pytest.mark.parametrize("pa", ["de_xuat", "tiet_kiem"])
def test_k01_bon_gio(cfg, pa):
    b = chay_lai(mau("01 04:13:36", "01 04:13:35"), cfg, phuong_an=pa)
    t = b["dot"][0]["phuong_an"][0]
    assert t["so_diem"] == 1 and t["so_don"] == 2
    assert set(t["gio_giao"].values()) == {"2000-10-01T08:13:36"}
    assert b["tong_hop"]["so_don_tre"] == 1


# [AI] Prompt: "Kiểm tra giờ đi thay cho giờ chuẩn bị cũ, nhận đúng giây và dời giây kế."
def test_k02_chot(cfg):
    b = chay_lai(mau("01 08:07:36", "01 08:07:37"), cfg)
    assert [d["so_moi"] for d in b["dot"]] == [1, 0, 1, 0]
    assert b["dot"][0]["gio_xuat_phat"] == "08:07:36"


# [AI] Prompt: "Kiểm tra dời vì Q, tồn qua ngày và tách đơn chưa đến lượt."
def test_k03_ton(cfg):
    d = mau("01 12:00:00", "01 12:30:00", "02 14:00:00", "02 14:00:00")
    d.loc[1, "lat"] = 10.801
    for l in cfg["lich"]:
        l["Q"] = 1
    b = chay_lai(d, cfg)
    assert b["dot"][2]["so_lan_bi_doi"] == {"1": 1}
    assert b["dot"][4]["ton_dau"] == 1 and b["dot"][4]["so_giao"] == 1
    assert b["cho_dot_dau"] == ["2", "3"] and not b["ton"]


# [AI] Prompt: "Giữ đủ hai bản ghi ở hai khu, kiểm tra đọc báo cáo JSON cho W1."
def test_k04_w1(cfg, tmp_path):
    d = mau("01 07:00:00", "01 07:00:00")
    d.loc[1, "aoi_id"] = "B"
    luu(chay_lai(d, cfg), tmp_path)
    b = json.loads((tmp_path / "bao_cao.json").read_text(encoding="utf8"))
    for z in [0, 1]:
        assert lay_ket_qua(b, "10-01", 1, z)["phuong_an"][0]["don"] == [str(z)]
    with pytest.raises(KeyError):
        lay_ket_qua(b, "10-01", 1, 9)


# [AI] Prompt: "Kiểm tra tỷ lệ nghỉ và khả năng lặp lại cho năm seed."
@pytest.mark.parametrize("nghi", [0.1, 0.2])
def test_k05_nghi(cfg, nghi):
    d = mau(*(["01 12:00:00"] * 10))
    d["courier_id"] = d.order_id
    d["lat"] += d.index * 0.0002
    for seed in range(5):
        b = chay_lai(d, cfg, seed=seed, nghi=nghi)
        assert b == chay_lai(d, cfg, seed=seed, nghi=nghi)
        assert b["dot"][0]["shipper_nghi"] == []
        assert len(b["dot"][2]["shipper_nghi"]) == round(10 * nghi)
        for m in b["dot"]:
            assert all(t["shipper"] not in m["shipper_nghi"] for t in m["phuong_an"])


# [AI] Prompt: "Thử hai khu gốc cùng ngày. Một người không được đi hai tuyến chồng giờ."
def test_k06_chong(cfg):
    d = mau("01 08:00:00", "01 08:00:00")
    d.loc[1, "khu_goc"] = "R02"
    cfg["lich"] = [x for l in cfg["lich"] for x in (l, dict(l, goc="R02"))]
    b = chay_lai(d, cfg)
    assert b["dot"][2]["so_shipper"] == 0 and b["dot"][2]["ton_cuoi"] == 1
    assert b["dot"][6]["so_giao"] == 1
    assert lay_ket_qua(b, "10-01", 1, 0)["trang_thai"] == "THIEU_NANG_LUC"


# [AI] Prompt: "Giữ giờ đi vượt khung, sắp lại khi đợt 2 đi trước đợt 1."
def test_k07_dao_moc():
    p = {
        "Q": 7,
        "v_kmh": 15,
        "t_dv_phut": 6,
        "dot": [
            {
                "dot": 1,
                "bat_dau": "08:00",
                "ket_thuc": "08:15",
                "H_w": 0.25,
                "t_cho_phut": 61.5,
            },
            {
                "dot": 2,
                "bat_dau": "08:15",
                "ket_thuc": "08:45",
                "H_w": 0.5,
                "t_cho_phut": 27.2,
            },
        ],
    }
    lich = tao_lich({"R03": p})
    assert [m["dot"] for m in lich] == [2, 1] and lich[1]["vuot"]
    assert lich[1]["di"] == 9 * 3600 + 90


# [AI] Prompt: "Dùng tâm khi có, cách ly khi không có, không đưa lại đơn cách ly."
def test_k08_gps(cfg):
    d = mau("01 07:00:00", "01 07:00:00")
    d["lat"] = float("nan")
    d.loc[1, "aoi_id"] = "X"
    b = chay_lai(d, cfg)
    assert b["cach_ly"] == ["1"] and b["tong_hop"]["da_giao"] == 1
    assert len([s for s in b["ngoai_le"] if s["trang_thai"] == "THIEU_TOA_DO"]) == 2


# [AI] Prompt: "Kiểm tra hết giờ và bảo vệ lỗi lập trình."
def test_k09_timeout(cfg):
    d = mau("01 07:00:00", "01 07:00:00")
    b = chay_lai(d, cfg, bo_giai=Mock(side_effect=TimeoutError))
    assert (
        b["dot"][0]["trang_thai"] == "PHUONG_AN_DU_PHONG"
        and b["tong_hop"]["da_giao"] == 2
    )
    with pytest.raises(RuntimeError):
        chay_lai(d, cfg, bo_giai=Mock(side_effect=RuntimeError))


# [AI] Prompt: "Từ chối kết quả làm mất hoặc nhân đôi đơn."
@pytest.mark.parametrize("ds", [[], ["D", "D"]])
def test_k10_mat_lap(ds):
    with pytest.raises(ValueError, match="trùng"):
        kiem_tra(
            {"phuong_an": [], "don_doi_dot": [{"order_id": ma} for ma in ds]},
            ["D"],
            [],
            {},
        )


# [AI] Prompt: "Kiểm tra phân bổ K theo tỷ lệ TN và K nhỏ hơn Z."
def test_k11_phan_bo(cfg):
    assert [len(x) for x in chia_nguoi(list(range(13)), cfg["ty_le"]).values()] == [
        7,
        6,
    ]
    with pytest.raises(ValueError, match="K < Z"):
        chia_nguoi(["S"], cfg["ty_le"])


# [AI] Prompt: "Kiểm tra sức chứa tính theo đơn thay vì số điểm."
def test_k12_ghep():
    diem = [(10.8, 106.661), (10.8, 106.662)]
    assert len(ghep_tuyen(diem, (10.8, 106.66), 2, 15, 0.1, 1, [2, 1])) == 2
    assert len(ghep_tuyen(diem, (10.8, 106.66), 3, 15, 0.1, 1, [2, 1])) == 1


# [AI] Prompt: "Đối soát tệp riêng trên validation, không truyền nhãn thật vào điều phối."
@pytest.mark.skipif(
    not all(
        (DATA / ten).is_file()
        for ten in (
            "don.parquet",
            "tham_so.json",
            "tram.csv",
            "shipper_ngay.csv",
            "phan_vung.json",
            "khu_de_xuat.csv",
        )
    ),
    reason="Cần bộ dữ liệu riêng của TB",
)
@pytest.mark.parametrize("pa", ["de_xuat", "tiet_kiem"])
def test_k13_du_lieu(pa):
    df, cfg = doc_du_lieu(tap="val")
    assert len(df) == 9558 and len(cfg["lich"]) == 48 and len(cfg["gan"]) == 450
    assert not {"tre", "t_giao", "delivery_time"}.intersection(df.columns)
    assert cfg["ty_le_tram"] == pytest.approx(6162 / 29746)
    b = chay_lai(df[df.ngay == df.ngay.min()], cfg, phuong_an=pa)
    assert len(b["dot"]) == 96
    assert all(
        x["ton_dau"] + x["so_moi"] == x["so_giao"] + x["ton_cuoi"] for x in b["dot"]
    )


# [AI] Prompt: "Kiểm tra CLI chính nhận tham số W2 trước khi phân tích, mặc định test."
def test_k14_cli(monkeypatch):
    import main
    import src.replay

    fn = Mock()
    monkeypatch.setattr(src.replay, "chay_lenh", fn)
    monkeypatch.setattr("sys.argv", ["main.py"])
    main.main()
    assert fn.call_args.args[0].tap == "test"
    assert fn.call_args.args[0].lich == "tram"
    monkeypatch.setattr(
        "sys.argv",
        [
            "main.py",
            "--tap",
            "val",
            "--nghi",
            "0.2",
            "--kich-ban",
            "KB3",
            "--phuong-an",
            "de_xuat",
            "--tu-ngay",
            "2000-09-01",
        ],
    )
    main.main()
    a = fn.call_args.args[0]
    assert (a.tap, a.nghi, a.phuong_an, str(a.tu_ngay)) == (
        "val",
        0.2,
        "de_xuat",
        "2000-09-01",
    )


# [AI] Prompt: "Giữ hai biên ngày và từ chối khoảng rỗng hoặc đảo ngược."
def test_k15_ngay():
    from src.replay import loc_ngay

    df = mau("01 08:00", "02 08:00", "03 08:00")
    a, b, c = df.ngay.dt.date
    assert list(loc_ngay(df, b, c).order_id) == ["1", "2"]
    with pytest.raises(ValueError):
        loc_ngay(df, c, a)
    with pytest.raises(ValueError):
        loc_ngay(df.iloc[:1], b)


# [AI] Prompt: "Chèn khoảng cách thử cho hai bộ chia, cùng GPS chỉ phục vụ một lần."
@pytest.mark.parametrize("pa", ["de_xuat", "tiet_kiem"])
def test_k16_km(cfg, pa):
    df = mau("01 07:00", "01 07:01")
    df["lat"] = 10.81
    b = chay_lai(df, cfg, phuong_an=pa, khoang_cach_km=lambda a, b: 1.5)
    t = b["dot"][0]["phuong_an"][0]
    assert t["km"] == 3 and t["gio_lam"] == pytest.approx(0.3)
    assert (t["so_diem"], t["so_don"]) == (1, 2)


# [AI] Prompt: "Nhận k_w và shipper từ bộ giải, từ chối người vắng hoặc vượt số có mặt."
def test_k17_bo_giai(cfg):
    from src.replay import nguoi_dieu
    from src.tiet_kiem import chia_don

    def giai(z, dot, df, ds, p):
        kq = chia_don(z, dot, df.to_dict("records"), ds, p)
        return dict(kq, k_w=1, shipper=ds[:1])

    b = chay_lai(mau("01 07:00", "01 07:01"), cfg, bo_giai=giai)
    d = b["dot"][0]
    assert d["k_w"] == 1 and d["shipper_dieu"] == ["0"]
    with pytest.raises(ValueError):
        nguoi_dieu(dict(d, k_w=2, shipper=["0"]), ["0"])
    with pytest.raises(ValueError):
        nguoi_dieu(dict(d, k_w=1, shipper=["X"]), ["0"])


# [AI] Prompt: "KB3 phải đối soát K_D với số người có mặt trước khi chọn nghỉ."
def test_k18_k_d(cfg):
    df = mau("01 07:00", "01 07:01")
    cfg["k_theo_ngay"] = {df.ngay.iloc[0]: 3}
    with pytest.raises(ValueError, match="K_D"):
        chay_lai(df, cfg, nghi=0.2)


# [AI] Prompt: "Không chọn tuyến vượt thời lượng do chiều về dài hơn chiều đi."
def test_k19_chieu_ve():
    hub = (10.8, 106.66)

    def do_km(a, b):
        return 1 if a == hub else 20

    assert ghep_tuyen([(10.81, 106.66)], hub, 2, 15, 0.1, 1, [1], do_km) == []


# [AI] Prompt: "Kiểm tra thời gian cả chuyến gồm lượt về, tách thời gian chờ và độ dài đợt."
@pytest.mark.parametrize("pa", ["de_xuat", "tiet_kiem"])
def test_k20_h(cfg, pa):
    df = mau("01 07:00", "01 07:00")
    df["lat"] = 10.81
    b = chay_lai(df, cfg, phuong_an=pa, khoang_cach_km=lambda a, b: 44.25)
    d = b["dot"][0]
    assert d["H"] == 6 and d["H_phut"] == 360 and d["so_giao"] == 2
    assert d["phuong_an"][0]["gio_lam"] == pytest.approx(6)
    assert b["dot"][2]["so_shipper"] == 0
    b = chay_lai(df, cfg, phuong_an=pa, khoang_cach_km=lambda a, b: 44.25, h_phut=359)
    assert b["tong_hop"]["ton"] == 2


# [AI] Prompt: "Chấp nhận lịch không có H_w, chuyến có thể kết thúc sau 21 giờ."
def test_k21_sau_21(cfg):
    cfg["lich"] = tao_lich(
        {
            "R01": {
                "Q": 2,
                "v_kmh": 15,
                "t_dv_phut": 6,
                "dot": [
                    {"dot": 1, "bat_dau": "20:55", "ket_thuc": "21:00", "t_cho_phut": 2}
                ],
            }
        }
    )
    b = chay_lai(mau("01 20:56", "01 20:56"), cfg)
    assert b["dot"][0]["phuong_an"][0]["ve_tram"].endswith("21:03:00")


# [AI] Prompt: "Từ chối H bằng không, âm hoặc không hữu hạn."
@pytest.mark.parametrize("h", [0, -1, float("nan"), float("inf")])
def test_k22_h_sai(cfg, h):
    with pytest.raises(ValueError, match="H phải"):
        chay_lai(mau("01 07:00", "01 07:00"), cfg, h_phut=h)


# [AI] Prompt: "So sánh mọi k hợp lệ, kiểm tra nhóm M, lambda và trường hợp quá tải."
def test_k23_so_sanh():
    from src.replay import doi_chieu_k

    df = mau("01 07:00", "01 07:00", "01 07:00")
    ds = ["A", "B", "C"]
    p = {"Q": 2, "H": 6, "t_dv": 0.1}

    def tao(k):
        return {
            "shipper": ds[:k],
            "k_w": k,
            "chi_so": {"so_don_tre": 0},
            "don_doi_dot": [{"order_id": str(i)} for i in range(k, 3)],
            "phuong_an": [
                {"shipper": ds[i], "don": [str(i)], "so_don": 1, "km": 2, "gio_lam": 1}
                for i in range(k)
            ],
        }

    fn = Mock(side_effect=tao)
    assert doi_chieu_k(df, ds, p, fn, {"2"}, 0.1)[1] == 3
    assert [c.args[0] for c in fn.call_args_list] == [2, 3]
    assert doi_chieu_k(df, ds, p, tao, {}, 0.1)[1] == 2
    assert doi_chieu_k(df, ds, p, tao, {"2"}, 1)[1] == 2
    assert doi_chieu_k(df, ds[:1], p, tao, {"2"}, 1)[1] == 1


# [AI] ChatGPT, 02/01/2027, người yêu cầu: W2 – Nguyễn Quang Trung Kiên.
# [AI] Prompt (diễn giải): "Chạy lịch trạm của TN bằng dữ liệu tự tạo, kiểm tra đợt phụ, chờ, đợt cuối và thống kê trễ."
def test_k24_lich_tram():
    from src.replay import CauHinh, ThamSoB, chay_lai as chay_tram, tao_dot, tong_hop

    df = mau("01 08:00", "01 08:01", "01 21:01")
    df["p_o"] = 0.2
    ts = ThamSoB(Q=22, H=360, v=15, t_dv=6, hub=(10.8, 106.66), lam=0.3, tsp="2opt")
    cfg = CauHinh(ts, ["08:00"], {1: 10}, "de_xuat")
    assert tao_dot(["08:00"], "10:00") == [(480, 1), (540, 1)]
    ra, nk = chay_tram(df, {"A": 0}, {0: 1.0}, cfg)
    assert ra.t_giao_sim.iloc[:2].dt.strftime("%H:%M").tolist() == ["08:16", "09:16"]
    assert nk.loc[nk["dot"] > 0, "gio_lam"].tolist() == pytest.approx([0.1, 0.1])
    assert tong_hop(ra, nk, 360)["so_don_tre"] == 1


# [AI] Prompt (diễn giải): "Kiểm tra cách ánh xạ tên phương án và ưu tiên tham số từ tệp riêng trong lịch trạm."
@pytest.mark.parametrize(
    "pa,ten", [(pa, pa) for pa in ("de_xuat", "khong_do_gap", "gmm", "kmeans", "xoay_vong", "khong_p_o")]
)
def test_k25_tich_hop(tmp_path, monkeypatch, cfg, pa, ten):
    from argparse import Namespace
    import src.replay as rp

    train = mau("01 08:00", "01 08:02")
    train["tap"] = "train"
    train["courier_id"] = "S1"  # Hai đơn của cùng một chuyến, Q = 2.
    train["t_giao"] = train.t_nhan + pd.Timedelta(minutes=12)
    train.to_parquet(tmp_path / "don.parquet")
    pd.DataFrame({"order_id": [0, 1], "p_o": [0.1, 0.3]}).to_parquet(
        tmp_path / "nguy_co_tre.parquet"
    )
    (tmp_path / "tham_so_B.json").write_text('{"Z":2,"H_phut":320,"so_sanh":{"gmm":{"H_phut":330,"lam":0.2},"kmeans":{"H_phut":345,"lam":0.1},"khong_do_gap":{"H_phut":240}}}')
    monkeypatch.setattr(rp, "GOC", tmp_path)
    args = Namespace(
        data=tmp_path,
        tsp="2opt",
        tap="val",
        h_phut=None,
        phuong_an=pa,
        seed=0,
        kich_ban="KB1",
    )
    rp.chay_tram(args, mau("02 07:00", "02 07:01"), cfg, 0, "")
    report = json.loads(next(tmp_path.rglob("bao_cao.json")).read_text(encoding="utf8"))
    c = report["cau_hinh"]
    assert (c["H_phut"], c["lam"], c["phuong_an"], c["so_don_dung_lich_su"]) == (
        {"gmm": 330, "kmeans": 345, "khong_do_gap": 240}.get(pa, 320),
        {"gmm": 0.2, "kmeans": 0.1}.get(pa),
        ten,
        0,
    )
    assert report["tong_hop"]["da_giao"] == 2


# [AI] ChatGPT, 02/01/2027, người yêu cầu: W2 – Nguyễn Quang Trung Kiên.
# [AI] Prompt (diễn giải): "Kiểm tra tên phương án trên main của TN và từ chối cú pháp trạm cũ."
@pytest.mark.parametrize("pa", ["kmeans", "de_xuat", "thuc_te", "muc_tran", "gmm", "khong_do_gap"])
def test_k26_cli_cf(monkeypatch, pa):
    import main
    import src.replay as rp

    fn = Mock()
    monkeypatch.setattr(rp, "chay_lenh", fn)
    monkeypatch.setattr("sys.argv", ["main.py", "--tap", "val", "--phuong-an", pa])
    main.main()
    a = fn.call_args.args[0]
    assert a.phuong_an == pa and not hasattr(a, "tram")
    monkeypatch.setattr("sys.argv", ["main.py", "--tram", "TB"])
    with pytest.raises(SystemExit) as exc:
        main.main()
    assert exc.value.code == 2


# [AI] Prompt (diễn giải): "Đối chiếu giờ giao thật và tính lại, không lấy đơn nằm ngoài khoảng ngày."
def test_k27_thuc_te(monkeypatch, tmp_path, cfg):
    from argparse import Namespace
    import src.replay as rp

    df = mau("01 07:00", "01 07:00", "02 07:00")
    df["tap"] = "val"
    df["t_giao"] = df.han_giao + pd.Timedelta(minutes=1)
    df.to_parquet(tmp_path / "don.parquet")
    monkeypatch.setattr(rp, "GOC", tmp_path)
    args = Namespace(kich_ban="KB1", data=tmp_path, tap="val")
    rp.chay_thuc_te(
        args,
        df.iloc[:2].drop(columns="t_giao"),
        cfg["hub"],
        15,
        6,
        {1: 10},
        ["07:00"],
        "",
    )
    bc = json.loads(next(tmp_path.rglob("bao_cao.json")).read_text(encoding="utf8"))
    assert bc["dau_vao"] == 2 and bc["gio_thuc_te"]["so_don_tre"] == 2
    assert bc["tinh_lai"]["so_don_tre"] == 0
    args.kich_ban = "KB3"
    with pytest.raises(ValueError, match="KB1"):
        rp.chay_thuc_te(args, df, cfg["hub"], 15, 6, {1: 10}, ["07:00"], "")


# [AI] ChatGPT, 02/01/2027, người yêu cầu: W2 – Nguyễn Quang Trung Kiên.
# [AI] Prompt (diễn giải): "Kiểm tra W1 lấy đúng một đợt sau khi lưu JSON, cả khi không có đơn."
def test_k28_w1_tram(tmp_path):
    import src.replay as rp

    df = mau("01 07:00", "01 07:01")
    df["p_o"] = 0.1
    ts = rp.ThamSoB(22, 360, 15, 6, (10.8, 106.66), tsp="2opt")
    cfg = rp.CauHinh(ts, ["08:00"], {1: 10}, "de_xuat", gio_ket_thuc="10:00")
    args = (df, {"A": 0}, {0: 0.5, 1: 0.5}, cfg)
    goc, nk0 = rp.chay_lai(*args)
    cfg.nhat_ky_w1 = []
    ra, nk = rp.chay_lai(*args)
    pd.testing.assert_frame_equal(goc, ra)
    pd.testing.assert_frame_equal(nk0.drop(columns="giay"), nk.drop(columns="giay"))
    ds = rp._hoan_tat_w1(cfg.nhat_ky_w1, ra, cfg, [0, 1], [])
    assert len(ds) == 4
    b = {"dot": ds, "cau_hinh": {"lich": "tram"}}
    (tmp_path / "bao_cao.json").write_text(json.dumps(b), encoding="utf8")
    k = rp.lay_ket_qua(tmp_path, "10-01", 1, 0)
    assert set(k) == set(rp.KetQuaDot.__annotations__)
    t = k["phuong_an"][0]
    assert t["so_diem"] == 1 and t["so_don"] == 2 and t["don"] == t["don_da_giao"]
    assert t["xuat_phat"].endswith("08:10:00")
    assert rp.lay_ket_qua(b, "10-01", 1, 1)["phuong_an"] == []
    with pytest.raises(KeyError):
        rp.lay_ket_qua(b, "10-01", 3, 1)
    with pytest.raises(ValueError):
        rp.lay_ket_qua(b, "10-01", 1, 0, "R01")


# [AI] Prompt (diễn giải): "KB3 thu hồi đơn chưa giao, dời khi không còn người rảnh và chuyển tồn sang ngày sau."
def test_k29_thu_hoi():
    import src.replay as rp

    df = mau("01 10:50", "02 12:20")
    df["p_o"] = 0.2
    ts = rp.ThamSoB(22, 360, 15, 6, (10.8, 106.66), tsp="2opt")
    cfg = rp.CauHinh(
        ts,
        ["08:00", "11:00"],
        {1: 0, 2: 60},
        "de_xuat",
        gio_ket_thuc="13:00",
        nhat_ky_w1=[],
    )
    ra, nk = rp.chay_lai(df, {"A": 0}, {0: 1.0}, cfg, nghi_giua_ngay=0.2)
    logs = []
    ds = rp._hoan_tat_w1(cfg.nhat_ky_w1, ra, cfg, [0], logs)
    assert ds[3]["phuong_an"][0]["don_thu_hoi"] == ["0"]
    assert ds[3]["phuong_an"][0]["don_da_giao"] == []
    assert ds[4]["don_doi_dot"][0]["so_lan_bi_doi"] == 1
    assert ds[4]["trang_thai"] == "THIEU_NANG_LUC"
    assert ds[5]["phuong_an"][0]["don_da_giao"] == ["0"]
    assert sum(e["ly_do"] == "KB3_THU_HOI" for e in logs) == 1


# [AI] Prompt (diễn giải): "Báo rõ khi tệp cũ thiếu dữ liệu đợt hoặc đường dẫn OSM không phù hợp."
def test_k30_bao_cao_cu():
    import src.replay as rp

    with pytest.raises(ValueError, match="thiếu nhật ký"):
        rp.lay_ket_qua({"tong_hop": {}}, "09-01", 1)


# [AI] Prompt (diễn giải): "Kiểm tra ma trận đường có hướng và hai chặng A* của W1 bằng GraphML tự tạo."
def test_k31_do_thi(tmp_path):
    ox = pytest.importorskip("osmnx")
    import networkx as nx
    from src.osm import tai_do_thi, KhoangCachDuong
    from src.replay import _ve_tuyen_w1
    from src.dispatch import ThamSoB, ma_tran_kc
    import numpy as np

    g = nx.MultiDiGraph(crs="EPSG:4326")
    g.add_node(1, x=106.66, y=10.8)
    g.add_node(2, x=106.661, y=10.8)
    g.add_edge(1, 2, length=150.0)
    g.add_edge(2, 1, length=200.0)
    tep = tmp_path / "w1.graphml"
    ox.save_graphml(g, tep)
    kc = KhoangCachDuong(tai_do_thi(tep))
    hub = (10.8, 106.66)
    ts = ThamSoB(22, 360, 15, 6, hub, ham_kc=kc)
    mat = ma_tran_kc(np.array([10.8]), np.array([106.661]), ts)
    assert mat[0, 1] == pytest.approx(0.15) and mat[1, 0] == pytest.approx(0.2)
    t = {"diem": [[10.8, 106.661]]}
    _ve_tuyen_w1([{"phuong_an": [t]}], kc, hub)
    assert t["duong_osm"][0] == [list(hub), [10.8, 106.661]]
    assert t["duong_osm"][1] == t["duong_osm"][0][::-1]
    assert not t["doan_thieu"]


# [AI] ChatGPT, 02/01/2027, người yêu cầu: W2 – Nguyễn Quang Trung Kiên.
# [AI] Prompt (diễn giải): "Tạo lịch một khu TB để thử các biên cấu hình mà không cần dữ liệu riêng."
@pytest.fixture
def tham_so_khu():
    return {
        "Q": 2, "v_kmh": 15, "t_dv_phut": 6,
        "dot": [{"dot": 1, "bat_dau": "08:00", "ket_thuc": "09:00", "t_cho_phut": 0}],
    }


# [AI] Prompt (diễn giải): "Từ chối tham số khu sai kiểu, ngoài miền hoặc không hữu hạn."
@pytest.mark.parametrize("ten,gia_tri", [
    ("v_kmh", 1.7), ("v_kmh", 41), ("v_kmh", float("nan")), ("v_kmh", None),
    ("t_dv_phut", 0), ("t_dv_phut", True), ("Q", 0), ("Q", 1.5),
    ("t_cho_phut", None), ("t_cho_phut", -1), ("t_cho_phut", float("nan")),
    ("t_cho_phut", float("inf")), ("t_cho_phut", "10"), ("t_cho_phut", 960),
])
def test_k32_tham_so_sai(tham_so_khu, ten, gia_tri):
    dich = tham_so_khu["dot"][0] if ten == "t_cho_phut" else tham_so_khu
    dich[ten] = gia_tri
    with pytest.raises(ValueError, match="R01"):
        tao_lich({"R01": tham_so_khu})


# [AI] Prompt (diễn giải): "Chấp nhận hai biên tốc độ, bỏ qua t_cb và giữ mốc đi vượt khung trong ngày."
@pytest.mark.parametrize("v", [5, 40])
def test_k33_bien_v(tham_so_khu, v):
    tham_so_khu["v_kmh"] = v
    tham_so_khu["dot"][0]["t_cho_phut"] = 120
    lich = tao_lich({"R01": tham_so_khu})
    tham_so_khu["t_cb_phut"] = 999
    assert lich == tao_lich({"R01": tham_so_khu})
    assert lich[0]["v"] == v and lich[0]["t_dv"] == pytest.approx(0.1)
    assert lich[0]["di"] == 36000 and lich[0]["vuot"]


# [AI] Prompt (diễn giải): "Ghi cùng báo cáo hai lần và đối chiếu số dòng, nội dung từng nhật ký."
def test_k34_ghi_lai(cfg, tmp_path):
    df = mau("01 07:00", "01 07:01")
    df.loc[0, ["lat", "lng"]] = 0
    b = chay_lai(df, cfg)
    assert b["ngoai_le"]
    luu(b, tmp_path)
    luu(b, tmp_path)
    doc = json.loads((tmp_path / "bao_cao.json").read_text(encoding="utf8"))
    assert doc["tong_hop"] == b["tong_hop"]
    for ten in ("dot", "ngoai_le"):
        dong = (tmp_path / f"{ten}.jsonl").read_text(encoding="utf8").splitlines()
        assert [json.loads(x) for x in dong] == doc[ten]


# [AI] Prompt (diễn giải): "Đối soát đơn dời nhiều đợt qua đêm, sức chứa và giờ giao cho hai bộ chia."
@pytest.mark.parametrize("pa", ["de_xuat", "tiet_kiem"])
def test_k35_doi_nhieu_dot(cfg, pa):
    df = mau("01 07:00:00", "01 07:01:00", "01 07:02:00", "02 13:00:00", "02 13:00:01")
    df["lat"] += df.index * 0.001
    for m in cfg["lich"]:
        m["Q"] = 1
    b = chay_lai(df, cfg, phuong_an=pa)
    nhan = df.set_index("order_id").t_nhan
    truoc = {}
    giao = []
    for d in b["dot"]:
        if d["khu"] != 0:
            continue
        assert d["ton_dau"] == len(truoc)
        assert d["so_moi"] + d["ton_dau"] == d["so_giao"] + d["ton_cuoi"]
        moi = d["so_lan_bi_doi"]
        assert all(n == truoc.get(ma, 0) + 1 for ma, n in moi.items())
        truoc = moi
        di = pd.Timestamp("2000-" + d["ngay"] + " " + d["gio_xuat_phat"])
        for t in d["phuong_an"]:
            assert len(t["don"]) <= d["Q"] and t["gio_lam"] <= d["H"]
            for ma in t["don"]:
                assert nhan[ma] <= di <= pd.Timestamp(t["gio_giao"][ma])
                giao.append(ma)
    assert list(b["dot"][2]["so_lan_bi_doi"].values()) == [2]
    assert b["dot"][4]["ton_dau"] == 1
    assert sorted(giao) == ["0", "1", "2", "3"]
    assert b["cho_dot_dau"] == ["4"] and not b["ton"]


# [AI] Prompt (diễn giải): "Đảo nhãn và thời điểm giao thực tế của tập chạy, kiểm tra phương án giữ nguyên."
def test_k36_khong_dung_tuong_lai(cfg):
    df = mau("01 07:00", "01 07:01")
    df["tre"] = [1, 0]
    df["t_giao"] = df.han_giao + pd.Timedelta(minutes=30)
    b = chay_lai(df, cfg)
    assert b == chay_lai(df.assign(tre=1 - df.tre, t_giao=pd.NaT), cfg)
    assert b["tong_hop"]["da_giao"] == 2 and not b["ton"]


# [AI] Prompt (diễn giải): "Kiểm tra mức H và lambda của notebook 09, ưu tiên H từ dòng lệnh."
def test_k37_tham_so_so_sanh():
    from src.replay import tham_so_phuong_an as chon

    assert chon({}, "khong_do_gap", None) == (240, None)
    assert chon({}, "de_xuat", None) == (360, None)
    for pa in ("gmm", "kmeans"):
        assert chon({}, pa, None) == (360, 0.03)
        b = {"H_phut": 360, "so_sanh": {pa: {"H_phut": 300, "lam": 0.1}}}
        assert chon(b, pa, 250) == (250, 0.1)
        b["so_sanh"][pa]["lam"] = -1
        with pytest.raises(ValueError):
            chon(b, pa, None)


# [AI] Prompt (diễn giải): "Một người chỉ chở một đơn, hai đơn cùng điểm phải được bảo toàn khi không chọn được điểm."
def test_k38_diem_qua_tai():
    from src.dispatch import ThamSoB, chia_mot_dot

    d = pd.DataFrame(dict(order_id=["a", "b"], lat=10.8, lng=106.66, t_nhan=420,
                          h=660, so_lan_bi_doi=0, p_o=0.1))
    ts = ThamSoB(1, 360, 15, 6, (10.81, 106.67), tsp="2opt")
    kq = chia_mot_dot(d, ["s"], 480, 540, 490, ts)
    assert kq["k_w"] == 0 and not kq["chuyen"]
    assert kq["trang_thai"] == "THIEU_NANG_LUC" and sorted(kq["doi"]) == ["a", "b"]


# [AI] Prompt (diễn giải): "Phân biệt Clarke–Wright có và không xét độ gấp bằng hai đơn tranh cùng sức chứa."
def test_k39_uu_tien():
    from src.dispatch import ThamSoB, chia_mot_dot

    d = pd.DataFrame(dict(order_id=["som", "gap"], lat=[10.801, 10.802],
                          lng=106.66, t_nhan=[420, 425], h=[660, 510],
                          so_lan_bi_doi=0, p_o=0.1))
    ts = ThamSoB(1, 360, 15, 6, (10.8, 106.66), tsp="2opt")
    assert chia_mot_dot(d, ["s"], 480, 540, 490, ts, "de_xuat")["doi"] == ["som"]
    assert chia_mot_dot(d, ["s"], 480, 540, 490, ts, "khong_do_gap")["doi"] == ["gap"]


# [AI] Prompt (diễn giải): "Cả hai điểm vào phải từ chối tên clarke_wright đã bỏ."
def test_k40_ten_cu(monkeypatch):
    import main
    import src.replay as rp

    monkeypatch.setattr("sys.argv", ["main.py", "--phuong-an", "clarke_wright"])
    for cli in (main.main, rp.main):
        with pytest.raises(SystemExit) as exc:
            cli()
        assert exc.value.code == 2
