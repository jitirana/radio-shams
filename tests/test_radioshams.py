"""Host tests: run with  python3 -m pytest -q  (no radio needed)."""

from datetime import datetime, timedelta, timezone

import numpy as np
import pytest

from radioshams import config, observe, predict, rtlcsv, scan, spectrogram, web

CFG = config.load()
RX = CFG["receiver"]


def write_csv(path, sweeps=3):
    """Two hops per sweep, as rtl_power writes them (upconverted frequencies)."""
    lines = []
    for s in range(sweeps):
        t = f"2026-12-07, 03:00:0{s}"
        lines.append(f"{t}, 137000000, 137010000, 2000.00, 100, " + ", ".join(["-50"] * 5))
        lines.append(f"{t}, 137010000, 137020000, 2000.00, 100, " + ", ".join(["-40"] * 5))
    lines.append("2026-12-07, 03:00:09, 1420")             # truncated last line
    path.write_text("\n".join(lines) + "\n")


def test_rtl_power_command_adds_upconverter_offset():
    cmd = scan.rtl_power_cmd(RX, 30, "x.csv")
    assert cmd[0] == "rtl_power"
    assert cmd[cmd.index("-f") + 1] == "137000000:145000000:2000"
    assert cmd[cmd.index("-e") + 1] == "30m"
    assert cmd[cmd.index("-g") + 1] == "49.6"            # max gain behind the SpyVerter
    assert cmd[-1] == "x.csv"


def test_rtl_power_command_picks_device_by_serial():
    assert "-d" not in scan.rtl_power_cmd(dict(RX, device=""), 30, "x.csv")
    assert "-d" not in scan.rtl_power_cmd({k: v for k, v in RX.items() if k != "device"}, 30, "x.csv")
    cmd = scan.rtl_power_cmd(dict(RX, device="00000020"), 30, "x.csv")
    assert cmd[1:3] == ["-d", "00000020"]


def test_csv_read_joins_hops_and_removes_offset(tmp_path):
    p = tmp_path / "b.csv"
    write_csv(p)
    times, freqs, power = rtlcsv.read(p, RX["upconverter_hz"])
    assert len(times) == 3 and times[0] == datetime(2026, 12, 7, 3, 0, 0, tzinfo=timezone.utc)
    assert power.shape == (3, 10)
    assert freqs[0] == pytest.approx(17_001_000) and freqs[-1] == pytest.approx(17_019_000)
    assert np.all(power[:, :5] == -50) and np.all(power[:, 5:] == -40)


def test_flatten_removes_the_receiver_response():
    p = np.array([[-50, -40], [-50, -40], [-44, -40]], dtype=np.float32)
    rel = spectrogram.flatten(p)
    assert rel[0, 0] == 0 and rel[2, 0] == 6 and np.all(rel[:, 1] == 0)


def test_spectrogram_png(tmp_path):
    p = tmp_path / "b.csv"
    write_csv(p)
    out = tmp_path / "b.png"
    assert spectrogram.render(p, out, RX["upconverter_hz"])
    assert out.stat().st_size > 1000
    (tmp_path / "prediction.txt").write_text("x")
    day = tmp_path / "20261207"
    day.mkdir()
    out.rename(day / "b.png")
    web.write_index(tmp_path)
    assert "20261207/b.png" in (tmp_path / "index.html").read_text()


def test_cml3_and_io_rates():
    # CML III turns ~870.27 deg/day, Io ~203.4 deg/day (synodic): check over 1 h
    t0 = datetime(2026, 12, 7, 0, 0, tzinfo=timezone.utc)
    t1 = datetime(2026, 12, 7, 1, 0, tzinfo=timezone.utc)
    c0, i0 = predict.cml3_io_phase(t0)
    c1, i1 = predict.cml3_io_phase(t1)
    assert (c1 - c0) % 360 == pytest.approx(870.27 / 24, abs=0.1)
    assert (i1 - i0) % 360 == pytest.approx(203.4 / 24, abs=0.1)


def test_values_match_the_original_raforpi():
    # reference computed with Mario Cannistrà's raforpi.method2 (UT1 ~ UTC)
    c, i = predict.cml3_io_phase(datetime(2026, 12, 7, 3, 15, tzinfo=timezone.utc))
    assert c == pytest.approx(117.2544, abs=0.01) and i == pytest.approx(272.8026, abs=0.01)


def test_sources():
    assert predict.source(250, 230) == "Io-A"
    assert predict.source(250, 100) == "A"
    assert predict.source(150, 90) == "Io-B"
    assert predict.source(10, 240) == "Io-C"
    assert predict.source(50, 0) == ""


def test_prediction_only_when_jupiter_high_enough_and_sun_down():
    start = datetime(2026, 12, 7, tzinfo=timezone.utc)
    preds = predict.predict(CFG["station"], start, 2)
    assert preds
    obs = predict.observer(CFG["station"])
    for p in preds:
        alt, sun = predict.sky_alt(obs, p.time)
        assert alt >= 10 and not sun


def test_observing_modes():
    assert observe.allowed("jupiter", True, False)
    assert not observe.allowed("jupiter", True, True)
    assert observe.allowed("sun", False, True)
    assert observe.allowed("always", False, False)


def test_windows_merge_consecutive_steps():
    t = datetime(2026, 12, 11, 4, 45, tzinfo=timezone.utc)
    m = lambda k, src, alt: predict.Prediction(t + timedelta(minutes=15 * k), 0, 0, src, alt)
    wins = predict.windows([m(0, "Io-A", 50), m(1, "Io-A", 60), m(2, "Io-C", 65), m(5, "Io-C", 40)])
    assert [(w.source, w.max_alt) for w in wins] == [("Io-A", 60), ("Io-C", 65), ("Io-C", 40)]
    assert wins[0].end == t + timedelta(minutes=30)


def test_forecast_starts_now_and_marks_io():
    now = datetime(2026, 12, 11, 12, 7, tzinfo=timezone.utc)
    text = predict.forecast(CFG, now, days=2)
    assert "sex 11/12" in text and "qui 10/12" not in text
    assert "* 01:45-04:15  Io-A" in text          # night of 11 to 12 December, local time
    assert "Sol 05:14-17:44" in text


def test_forecast_after_midnight_shows_the_current_night():
    now = datetime(2026, 12, 12, 5, 0, tzinfo=timezone.utc)   # 02:00 local on the 12th
    text = predict.forecast(CFG, now, days=1)
    assert "noite de 11/12 para 12/12" in text
    assert "01:45" not in text                     # already past


def test_low_jupiter_is_left_out():
    text = predict.forecast(CFG, datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc), days=1)
    assert "22:15-22:30  Io-C" not in text          # Jupiter only 1 degree up


def test_burst_sim_sketch(tmp_path):
    """Compile burst_sim.ino on the PC with stub Arduino headers and run its checks."""
    import shutil
    import subprocess
    from pathlib import Path

    if not shutil.which("g++"):
        pytest.skip("g++ not installed")
    here = Path(__file__).parent / "burst_sim"
    exe = tmp_path / "burst_sim_test"
    subprocess.run(["g++", "-std=c++11", "-Wall", "-Wextra", "-Wno-unused-parameter",
                    f"-I{here}", "-o", str(exe), str(here / "host_test.cpp")], check=True)
    out = subprocess.run([str(exe)], capture_output=True, text=True, check=True).stdout
    assert "all tests passed" in out


def test_max_pool_keeps_a_one_bin_carrier():
    rel = np.zeros((3, 4000), dtype=np.float32)
    rel[:, 1234] = 20
    freqs = np.arange(4000) * 2000.0
    pooled, pf = spectrogram.max_pool(rel, freqs)
    assert pooled.shape[1] <= 600 and pooled.max() == 20 and len(pf) == pooled.shape[1]
