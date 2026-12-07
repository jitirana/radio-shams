"""Host tests: run with  python3 -m pytest -q  (no radio needed)."""

from datetime import datetime, timezone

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
        lines.append(f"{t}, 142000000, 142010000, 2000.00, 100, " + ", ".join(["-50"] * 5))
        lines.append(f"{t}, 142010000, 142020000, 2000.00, 100, " + ", ".join(["-40"] * 5))
    lines.append("2026-12-07, 03:00:09, 1420")             # truncated last line
    path.write_text("\n".join(lines) + "\n")


def test_rtl_power_command_adds_upconverter_offset():
    cmd = scan.rtl_power_cmd(RX, 30, "x.csv")
    assert cmd[0] == "rtl_power"
    assert cmd[cmd.index("-f") + 1] == "142000000:150000000:2000"
    assert cmd[cmd.index("-e") + 1] == "30m"
    assert cmd[-1] == "x.csv"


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


def test_prediction_only_when_jupiter_up_and_sun_down():
    start = datetime(2026, 12, 7, tzinfo=timezone.utc)
    preds = predict.predict(CFG["station"], start, 2)
    assert preds
    obs = predict.observer(CFG["station"])
    for p in preds:
        jup, sun = predict.sky(obs, p.time)
        assert jup and not sun


def test_observing_modes():
    assert observe.allowed("jupiter", True, False)
    assert not observe.allowed("jupiter", True, True)
    assert observe.allowed("sun", False, True)
    assert observe.allowed("always", False, False)
