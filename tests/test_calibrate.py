import math

import pytest

from adsb_pq.bench.calibrate import calibrate


def test_calibrate_synthetic_trace(tmp_path):
    f = tmp_path / "t.csv"
    rows = ["timestamp,icao,df"]
    for sec in range(60):
        for a in range(10):  # 10 aircraft, 5 msgs/s each
            for k in range(5):
                rows.append(f"{sec + k / 5 + a / 100},{a:06x},17")
    rows.append("5.0,abcdef,11")  # non-ADS-B frame ignored
    f.write_text("\n".join(rows))
    r = calibrate(f)
    assert r["distinct_aircraft"] == 10
    assert abs(r["mean_aircraft_in_view"] - 10) < 0.5
    assert abs(r["msg_rate_per_aircraft_hz"] - 5) < 0.5
    assert math.isclose(r["aloha_success_exp_minus_2G"], math.exp(-2 * r["offered_load_G"]))


def test_calibrate_rejects_empty(tmp_path):
    f = tmp_path / "e.csv"
    f.write_text("timestamp,icao\n")
    with pytest.raises(ValueError):
        calibrate(f)
