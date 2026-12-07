"""Jupiter-Io decametric storm prediction.

Port of raforpi.py (method2, ranges "modeset 2") from radio-astronomy-fftw by
Mario Cannistrà, MIT licence, Copyright (c) 2016 Mario Cannistrà. His code in turn
ports the QBasic program from
http://www.spaceacademy.net.au/spacelab/projects/jovrad/jovrad.htm

Changes: Python 3; pyephem only (no skyfield / de421 download); visibility is
checked at each step (Jupiter above the horizon, Sun below it) instead of from
rise/set times.

    python3 -m radioshams.predict [-s YYYYMMDD] [-d DAYS] [-i] [-t]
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
    jup_alt, sun_up = sky_alt(obs, when)
    return jup_alt > math.degrees(float(obs.horizon)), sun_up


def sky_alt(obs, when):
    """Return (Jupiter altitude in degrees, sun_up) at a UTC datetime."""
    obs.date = ephem.Date(when.replace(tzinfo=None))
    jup = ephem.Jupiter(obs)
    sun = ephem.Sun(obs)
    return math.degrees(float(jup.alt)), float(sun.alt) > float(obs.horizon)


@dataclass
class Prediction:
    time: datetime
    cml3: float
    io: float
    source: str
    jup_alt: float = 0.0


@dataclass
class Window:
    start: datetime
    end: datetime
    source: str
    max_alt: float


def predict(station, start, days, step_minutes=15, io_only=False, min_alt=10.0):
    """Predictions while Jupiter is at least `min_alt` degrees up and the Sun is down.

    Near the horizon a dipole hears almost nothing and houses and trees block the
    way, so low passes are left out.
    """
    obs = observer(station)
    horizon = max(min_alt, math.degrees(float(obs.horizon)))
    out = []
    t = start
    end = start + timedelta(days=days)
    while t < end:
        alt, sun_up = sky_alt(obs, t)
        if alt > horizon and not sun_up:
            cml3, io = cml3_io_phase(t)
            s = source(cml3, io)
            if s and (not io_only or s.startswith("Io")):
                out.append(Prediction(t, cml3, io, s, alt))
        t += timedelta(minutes=step_minutes)
    return out


def windows(preds, step_minutes=15):
    """Merge consecutive predictions of the same source into time windows."""
    step = timedelta(minutes=step_minutes)
    out = []
    for p in preds:
        w = out[-1] if out else None
        if w and w.source == p.source and p.time == w.end:
            w.end = p.time + step
            w.max_alt = max(w.max_alt, p.jup_alt)
        else:
            out.append(Window(p.time, p.time + step, p.source, p.jup_alt))
    return out


def sun_times(station, day_local, tz):
    """Local sunrise and sunset for a local date."""
    obs = observer(station)
    noon = datetime(day_local.year, day_local.month, day_local.day, 12, tzinfo=tz)
    obs.date = ephem.Date(noon.astimezone(timezone.utc).replace(tzinfo=None))
    rise = obs.previous_rising(ephem.Sun()).datetime().replace(tzinfo=timezone.utc)
    sett = obs.next_setting(ephem.Sun()).datetime().replace(tzinfo=timezone.utc)
    return rise.astimezone(tz), sett.astimezone(tz)


WEEKDAYS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]


def format_windows(station, wins, start, days, tz):
    """Plain-text forecast in local time, one block per local day."""
    min_alt = station.get("_min_alt", 10)
    lines = [f"Previsão para {station.get('name', 'a estação')} (horário local).",
             f"Só janelas com Júpiter a {min_alt:.0f}° ou mais acima do horizonte e o Sol abaixo.",
             "* = fonte ligada a Io (maior chance de tempestade)", ""]
    first = start.astimezone(tz).date()
    by_night = {}                  # a night belongs to the date of its evening
    for w in wins:
        by_night.setdefault((w.start.astimezone(tz) - timedelta(hours=12)).date(), []).append(w)
    if by_night and min(by_night) < first:
        first = min(by_night)      # started after midnight: show the current night
    for n in range(days):
        day = first + timedelta(days=n)
        nxt = day + timedelta(days=1)
        rise, sett = sun_times(station, day, tz)
        lines.append(f"{WEEKDAYS[day.weekday()]} {day:%d/%m}  Sol {rise:%H:%M}-{sett:%H:%M} (explosões solares)")
        lines.append(f"  noite de {day:%d/%m} para {nxt:%d/%m}:")
        day_wins = by_night.get(day, [])
        if not day_wins:
            lines.append("      sem janela de Júpiter")
        for w in day_wins:
            mark = "*" if w.source.startswith("Io") else " "
            s, e = w.start.astimezone(tz), w.end.astimezone(tz)
            lines.append(f"    {mark} {s:%H:%M}-{e:%H:%M}  {w.source:<5} Júpiter até {w.max_alt:2.0f}°"
                         f"   (UTC {w.start:%H:%M}-{w.end:%H:%M})")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def format_table(preds, tz=None):
    lines = ["UTC               local  CML III  Io phase  source"]
    for p in preds:
        local = p.time.astimezone(tz).strftime("%H:%M") if tz else ""
        lines.append(f"{p.time:%Y-%m-%d %H:%M}  {local:>5}  {p.cml3:7.1f}  {p.io:8.1f}  {p.source}")
    return "\n".join(lines)


def floor_to_step(when, step_minutes):
    when = when.replace(second=0, microsecond=0)
    return when - timedelta(minutes=when.minute % step_minutes)


def forecast(cfg, now=None, days=None, io_only=None):
    """Text forecast from `now` on (what the web page and the CLI show)."""
    from zoneinfo import ZoneInfo

    pc = cfg["prediction"]
    days = pc["days"] if days is None else days
    io_only = pc["io_only"] if io_only is None else io_only
    tz = ZoneInfo(cfg["station"]["timezone"])
    start = floor_to_step(now or datetime.now(timezone.utc), pc["step_minutes"])
    min_alt = pc.get("min_altitude_deg", 10)
    preds = predict(cfg["station"], start, days, pc["step_minutes"], io_only, min_alt)
    station = dict(cfg["station"], _min_alt=min_alt)
    return format_windows(station, windows(preds, pc["step_minutes"]), start, days, tz)


def main(argv=None):
    from zoneinfo import ZoneInfo

    cfg = config.load()
    pc = cfg["prediction"]
    ap = argparse.ArgumentParser(description="Jupiter-Io radio storm prediction")
    ap.add_argument("-s", "--start", help="start date YYYYMMDD (UTC), default now")
    ap.add_argument("-d", "--days", type=int, default=pc["days"])
    ap.add_argument("-i", "--io-only", action="store_true", default=pc["io_only"])
    ap.add_argument("-t", "--table", action="store_true", help="every step with CML III and Io phase")
    args = ap.parse_args(argv)

    now = (datetime.strptime(args.start, "%Y%m%d").replace(tzinfo=timezone.utc)
           if args.start else datetime.now(timezone.utc))
    if args.table:
        start = floor_to_step(now, pc["step_minutes"])
        preds = predict(cfg["station"], start, args.days, pc["step_minutes"], args.io_only,
                        pc.get("min_altitude_deg", 10))
        print(format_table(preds, ZoneInfo(cfg["station"]["timezone"])))
    else:
        print(forecast(cfg, now, args.days, args.io_only), end="")


if __name__ == "__main__":
    main()
