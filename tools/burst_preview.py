#!/usr/bin/env python3
"""Emulate what rtl_power records from burst_sim (8 min, 1 s rows, 2 kHz bins).

    python3 tools/burst_preview.py sim.csv && python3 -m radioshams.spectrogram sim.csv docs/burst_sim_preview.png
"""
import sys, numpy as np
from datetime import datetime, timedelta
PART=60000
def lcg(x): return (x*1664525+1013904223) & 0xFFFFFFFF
def pulse(ms):
    s,t,on=12345,0,True
    while True:
        s=lcg(s); ln=(500+(s>>16)%1500) if on else (300+(s>>16)%700)
        if ms<t+ln: return on
        t+=ln; on=not on
def part_hz(p,ms):
    if p==0: return 21e6
    if p==1: return 25e6-8e6*ms/PART
    if p==2:
        if not pulse(ms): return 0
        x=ms*2-PART; return 19e6+5e6*x*x/PART/PART
    return 0
out=sys.argv[1]; rng=np.random.default_rng(1)
t0=datetime(2026,12,8,12,0,0); off=120_000_000
hops=[(137_000_000+i*1_600_000) for i in range(5)]
with open(out,'w') as f:
    for sec in range(8*60):
        ts=t0+timedelta(seconds=sec)
        for hi,lo in enumerate(hops):
            n=800; v=rng.normal(-47,0.7,n)
            # this hop listens for 200 ms of the second
            for ms in range(sec*1000+hi*200, sec*1000+hi*200+200, 10):
                p=(ms//PART)%4; hz=part_hz(p,ms%PART)
                if hz:
                    k=int((hz+off-lo)/2000)
                    if 0<=k<n: v[k]=max(v[k],-20)
            f.write(f"{ts:%Y-%m-%d}, {ts:%H:%M:%S}, {lo}, {lo+1600000}, 2000.00, 100, "+", ".join(f"{x:.1f}" for x in v)+"\n")
