"""Jupiter-Io decametric storm prediction.

Port of raforpi.py (method2, ranges "modeset 2") from radio-astronomy-fftw by
Mario Cannistrà, MIT licence, Copyright (c) 2016 Mario Cannistrà. His code in turn
ports the QBasic program from
http://www.spaceacademy.net.au/spacelab/projects/jovrad/jovrad.htm

Changes: Python 3; pyephem only (no skyfield / de421 download); visibility is
checked at each step (Jupiter above the horizon, Sun below it) instead of from
rise/set times.

    python3 -m radioshams.predict [-s YYYYMMDD] [-d DAYS] [-i]
"""

import argparse
import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import ephem

from . import config


def cml3_io_phase(when):
    """Return (CML III, Io phase) in degrees for a UTC datetime (method2)."""
    kr = math.pi / 180.0
    jd = ephem.julian_date(ephem.Date(when.replace(tzinfo=None)))
    d = jd - 2435108.0
    v = (157.0456 + .0011159 * d) % 360.0
    m = (357.2148 + .9856003 * d) % 360.0
    n = (94.3455 + .0830853 * d + .33 * math.sin(kr * v)) % 360.0
    j = (351.4266 + .9025179 * d - .33 * math.sin(kr * v)) % 360.0
    a = 1.916 * math.sin(kr * m) + .02 * math.sin(kr * 2.0 * m)
    b = 5.552 * math.sin(kr * n) + .167 * math.sin(kr * 2.0 * n)
    k = j + a - b
    r = 1.00014 - .01672 * math.cos(kr * m) - .00014 * math.cos(kr * 2.0 * m)
    re = 5.20867 - .25192 * math.cos(kr * n) - .0061 * math.cos(kr * 2.0 * n)
    dt = math.sqrt(re * re + r * r - 2 * re * r * math.cos(kr * k))
    sp = r * math.sin(kr * k) / dt
    ps = sp / .017452
    dl = d - dt / 173.0
    pb = ps - b
    xi = 150.4529 * int(dl) + 870.4529 * (dl - int(dl))
    cml3 = (274.319 + pb + xi + .01016 * 51.0) % 360.0
    u1 = 101.5265 + 203.405863 * dl + pb
    u2 = 67.81114 + 101.291632 * dl + pb
    z = (2.0 * (u1 - u2)) % 360.0
    u1 = u1 + .472 * math.sin(kr * z)
    u1 = (u1 + 180.0) % 360.0
    return cml3, u1


def source(cml3, io):
    """Emission source for the given CML III / Io phase ("" if none). Modeset 2."""
    s = ""
    if 200.0 < cml3 < 290.0:
        s = "A"
        if 195.0 < io < 265.0:
            s = "Io-A"
    if 90.0 < cml3 < 200.0:
        s = "B"
        if 75.0 < io < 105.0:
            s = "Io-B"
    if cml3 > 290.0 or cml3 < 20.0:
        s = "C"
        if 225.0 < io < 250.0:
            s = "Io-C"
    return s


def observer(station):
    o = ephem.Observer()
    o.lat = str(station["latitude"])
    o.lon = str(station["longitude"])
    o.elevation = station.get("elevation_m", 0)
    o.pressure = 0              # US Naval Almanac convention, as in the original
    o.horizon = "-0:34"
    return o


def sky(obs, when):
    """Return (jupiter_up, sun_up) at a UTC datetime."""
    obs.date = ephem.Date(when.replace(tzinfo=None))
    jup = ephem.Jupiter(obs)
    sun = ephem.Sun(obs)
    return float(jup.alt) > float(obs.horizon), float(sun.alt) > float(obs.horizon)


@dataclass
class Prediction:
    time: datetime
    cml3: float
    io: float
    source: str


def predict(station, start, days, step_minutes=15, io_only=False):
    """Predictions while Jupiter is up and the Sun is down."""
    obs = observer(station)
    out = []
    t = start
    end = start + timedelta(days=days)
    while t < end:
        jup_up, sun_up = sky(obs, t)
        if jup_up and not sun_up:
            cml3, io = cml3_io_phase(t)
            s = source(cml3, io)
            if s and (not io_only or s.startswith("Io")):
                out.append(Prediction(t, cml3, io, s))
        t += timedelta(minutes=step_minutes)
    return out


def format_table(preds, tz=None):
    lines = ["UTC               local  CML III  Io phase  source"]
    for p in preds:
        local = p.time.astimezone(tz).strftime("%H:%M") if tz else ""
        lines.append(f"{p.time:%Y-%m-%d %H:%M}  {local:>5}  {p.cml3:7.1f}  {p.io:8.1f}  {p.source}")
    return "\n".join(lines)


def main(argv=None):
    from zoneinfo import ZoneInfo

    cfg = config.load()
    pc = cfg["prediction"]
    ap = argparse.ArgumentParser(description="Jupiter-Io radio storm prediction")
    ap.add_argument("-s", "--start", help="start date YYYYMMDD (UTC), default today")
    ap.add_argument("-d", "--days", type=int, default=pc["days"])
    ap.add_argument("-i", "--io-only", action="store_true", default=pc["io_only"])
    args = ap.parse_args(argv)

    if args.start:
        start = datetime.strptime(args.start, "%Y%m%d").replace(tzinfo=timezone.utc)
    else:
        start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    preds = predict(cfg["station"], start, args.days, pc["step_minutes"], args.io_only)
    print(format_table(preds, ZoneInfo(cfg["station"]["timezone"])))


if __name__ == "__main__":
    main()
