"""Read rtl_power CSV output into a (time x frequency) array.

Each rtl_power line is one hop of one sweep:
    date, time, hz_low, hz_high, hz_step, samples, dB, dB, ...
All hops that share a date/time form one sweep (one row of the spectrogram).
"""

from datetime import datetime, timezone

import numpy as np


def read(path, upconverter_hz=0):
    """Return (times, freqs_hz, power_db).

    times: list of UTC datetimes, one per sweep
    freqs_hz: 1-D array of bin centre frequencies, the upconverter offset removed
    power_db: 2-D array, shape (len(times), len(freqs_hz)); NaN where a hop is missing
    """
    sweeps = {}        # (date, time) -> {hz_low: (hz_step, values)}
    order = []
    with open(path) as f:
        for line in f:
            parts = [p.strip() for p in line.split(",")]
            if len(parts) < 7:
                continue
            try:
                key = (parts[0], parts[1])
                hz_low = int(float(parts[2]))
                hz_step = float(parts[4])
                values = np.array([float(v) for v in parts[6:]], dtype=np.float32)
            except ValueError:
                continue                       # partial last line of a killed run
            if key not in sweeps:
                sweeps[key] = {}
                order.append(key)
            sweeps[key][hz_low] = (hz_step, values)

    if not order:
        return [], np.array([]), np.empty((0, 0), dtype=np.float32)

    # frequency axis: the union of all hops seen
    hops = {}
    for key in order:
        for hz_low, (hz_step, values) in sweeps[key].items():
            if len(values) > len(hops.get(hz_low, (0, []))[1]):
                hops[hz_low] = (hz_step, values)
    freqs = []
    slices = {}
    for hz_low in sorted(hops):
        hz_step, values = hops[hz_low]
        start = len(freqs)
        freqs.extend(hz_low + (i + 0.5) * hz_step for i in range(len(values)))
        slices[hz_low] = (start, len(values))
    freqs = np.array(freqs) - upconverter_hz

    power = np.full((len(order), len(freqs)), np.nan, dtype=np.float32)
    times = []
    for row, key in enumerate(order):
        times.append(datetime.strptime(f"{key[0]} {key[1]}", "%Y-%m-%d %H:%M:%S")
                     .replace(tzinfo=timezone.utc))
        for hz_low, (_, values) in sweeps[key].items():
            start, n = slices[hz_low]
            n = min(n, len(values))
            power[row, start:start + n] = values[:n]
    return times, freqs, power
