"""Run one rtl_power block through the upconverter."""

import os
import subprocess


def rtl_power_cmd(rx, minutes, out_csv):
    """Build the rtl_power command for one block.

    The RTL-SDR is tuned to the HF band + the upconverter offset
    (17-25 MHz becomes 137-145 MHz with the 120 MHz SpyVerter).
    rx["device"] (optional) picks the dongle by serial number or index;
    needed when more than one RTL-SDR is plugged into the Pi.
    """
    off = rx["upconverter_hz"]
    start = rx["freq_start_hz"] + off
    stop = rx["freq_stop_hz"] + off
    dev = str(rx.get("device", "")).strip()
    return [
        "rtl_power",
        *(["-d", dev] if dev else []),
        "-f", f"{start}:{stop}:{rx['bin_hz']}",
        "-i", f"{int(rx['integration_s'])}",
        "-g", f"{rx['gain_db']}",
        "-p", f"{rx['ppm']}",
        "-c", f"{rx['crop']}",
        "-e", f"{int(minutes)}m",
        out_csv,
    ]


def run_block(rx, minutes, out_csv):
    """Scan for `minutes`; returns the rtl_power exit code."""
    env = dict(os.environ, TZ="UTC")       # rtl_power writes local time: force UTC
    cmd = rtl_power_cmd(rx, minutes, out_csv)
    print("scan:", " ".join(cmd), flush=True)
    return subprocess.run(cmd, env=env).returncode
