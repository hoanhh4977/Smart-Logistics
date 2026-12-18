# [AI] Prompt: "Tạo kiểm thử dữ liệu mẫu cho Web Demo W1: xác nhận CSV tồn tại,
# có đủ các cột mà app/streamlit_app.py sử dụng, có dữ liệu và tọa độ hợp lệ.
# Không sửa dữ liệu gốc và không phụ thuộc Streamlit khi chạy test."
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data" / "sample" / "delivery_sh_tram42_0701_0703.csv"
REQUIRED_COLUMNS = {
    "order_id", "region_id", "courier_id", "lng", "lat", "aoi_id",
    "accept_time", "delivery_time", "ds",
}


def test_web_demo_sample_exists_and_has_required_columns():
    assert SAMPLE.is_file(), f"Không tìm thấy dữ liệu mẫu: {SAMPLE}"
    frame = pd.read_csv(SAMPLE)
    assert not frame.empty
    assert REQUIRED_COLUMNS.issubset(frame.columns)


def test_web_demo_sample_has_valid_coordinates_and_dates():
    frame = pd.read_csv(SAMPLE)
    assert frame["lat"].between(-90, 90).all()
    assert frame["lng"].between(-180, 180).all()
    assert frame["accept_time"].notna().all()
    assert frame["delivery_time"].notna().all()
    assert set(frame["ds"].dropna().astype(int)).issubset({701, 702, 703})
