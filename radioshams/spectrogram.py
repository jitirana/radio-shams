"""Turn an rtl_power CSV block into a spectrogram PNG.

    python3 -m radioshams.spectrogram block.csv [out.png]
"""

import sys
from pathlib import Path

import numpy as np

from . import config, rtlcsv


def flatten(power_db):
    """Remove the receiver's frequency response: subtract each bin's median over time.

    What is left is the change against the background, so bursts stand out while
    steady carriers (broadcast stations) turn into flat lines near 0 dB.
    """
    return power_db - np.nanmedian(power_db, axis=0, keepdims=True)


def max_pool(rel, freqs, rows=600):
    """Shrink the frequency axis to about `rows` rows keeping each group's maximum.

    The PNG has ~550 pixels for ~4000 bins; plain resampling drops narrow signals
    (a carrier is one 2 kHz bin), the maximum keeps them.
    """
    k = max(1, -(-rel.shape[1] // rows))
    n = rel.shape[1] // k * k
    if k == 1:
        return rel, freqs
    with np.errstate(all="ignore"):
        pooled = np.nanmax(rel[:, :n].reshape(rel.shape[0], -1, k), axis=2)
    return pooled, freqs[:n].reshape(-1, k).mean(axis=1)


def render(csv_path, png_path, upconverter_hz, title=""):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    times, freqs, power = rtlcsv.read(csv_path, upconverter_hz)
    if len(times) < 2:
        return False
    rel, pfreqs = max_pool(flatten(power), freqs)
    lo, hi = np.nanpercentile(rel, [2, 99.5])

    fig, (ax, sx) = plt.subplots(1, 2, figsize=(13, 6), dpi=100, sharey=True,
                                 gridspec_kw={"width_ratios": [5, 1]})
    t0, t1 = mdates.date2num(times[0]), mdates.date2num(times[-1])
    im = ax.imshow(rel.T, origin="lower", aspect="auto", cmap="inferno",
                   vmin=lo, vmax=hi, interpolation="nearest",
                   extent=[t0, t1, pfreqs[0] / 1e6, pfreqs[-1] / 1e6])
    ax.xaxis_date()
    short = (times[-1] - times[0]).total_seconds() < 600
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S" if short else "%H:%M"))
    ax.set_xlabel("UTC")
    ax.set_ylabel("MHz")
    hm = "%H:%M:%S" if short else "%H:%M"
    ax.set_title(title or f"{times[0]:%Y-%m-%d} {times[0].strftime(hm)} - {times[-1].strftime(hm)} UTC")
    fig.colorbar(im, ax=ax, label="dB above median (max per row)", pad=0.01)

    # median spectrum: steady signals (stations, spurs) that the flattened
    # spectrogram hides on purpose
    sx.plot(np.nanmedian(power, axis=0), freqs / 1e6, lw=0.6, color="tab:blue")
    sx.set_xlabel("median dB")
    ax.set_ylim(pfreqs[0] / 1e6, pfreqs[-1] / 1e6)
    sx.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(png_path)
    plt.close(fig)
    return True


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(__doc__)
        return 2
    cfg = config.load()
    csv_path = Path(argv[0])
    png_path = Path(argv[1]) if len(argv) > 1 else csv_path.with_suffix(".png")
    ok = render(csv_path, png_path, cfg["receiver"]["upconverter_hz"])
    print(png_path if ok else "not enough data")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
