"""Main loop run by the systemd service.

While the observing mode allows it (see config: jupiter / sun / always), scan in
blocks of `block_minutes`, make one spectrogram per block, and keep the local
web page and the daily prediction up to date.

    python3 -m radioshams.observe
"""

import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from . import config, predict, scan, spectrogram, web


def allowed(mode, jupiter_up, sun_up):
    if mode == "always":
        return True
    if mode == "sun":
        return sun_up
    return jupiter_up and not sun_up        # "jupiter"


def refresh_prediction(cfg, data_dir, day):
    pc = cfg["prediction"]
    start = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
    preds = predict.predict(cfg["station"], start, pc["days"], pc["step_minutes"], pc["io_only"])
    text = predict.format_table(preds, ZoneInfo(cfg["station"]["timezone"]))
    (data_dir / "prediction.txt").write_text(text + "\n", encoding="utf-8")


def main():
    cfg = config.load()
    obs_cfg = cfg["observing"]
    rx = cfg["receiver"]
    data_dir = Path(obs_cfg["data_dir"])
    data_dir.mkdir(parents=True, exist_ok=True)
    observer = predict.observer(cfg["station"])
    last_day = None

    while True:
        now = datetime.now(timezone.utc)
        if now.date() != last_day:
            refresh_prediction(cfg, data_dir, now.date())
            web.write_index(data_dir)
            last_day = now.date()

        jup_up, sun_up = predict.sky(observer, now)
        if not allowed(obs_cfg["mode"], jup_up, sun_up):
            time.sleep(60)
            continue

        day_dir = data_dir / f"{now:%Y%m%d}"
        day_dir.mkdir(exist_ok=True)
        csv_path = day_dir / f"{now:%Y%m%d_%H%M}.csv"
        rc = scan.run_block(rx, obs_cfg["block_minutes"], str(csv_path))
        if rc != 0:
            print(f"rtl_power exit code {rc}; retrying in 60 s", flush=True)
            time.sleep(60)
        if csv_path.exists():
            try:
                spectrogram.render(csv_path, csv_path.with_suffix(".png"), rx["upconverter_hz"])
            except Exception as e:                       # keep observing whatever happens
                print(f"spectrogram failed: {e}", flush=True)
            if not obs_cfg["keep_csv"]:
                csv_path.unlink()
            web.write_index(data_dir)


if __name__ == "__main__":
    main()
