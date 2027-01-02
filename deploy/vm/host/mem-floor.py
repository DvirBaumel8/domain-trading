#!/usr/bin/env python3
# Zero-cost keep-alive: hold a fixed memory floor so Oracle Always Free does not see the VM as idle
# (reclaim needs CPU, network AND memory all < 20% p95 for 7 days). 5.5 GiB of 24 GB = ~23%.
import os, time
GIB = float(os.environ.get("FLOOR_GIB", "5.5"))
buf = bytearray(int(GIB * 1024**3))
page = 4096
while True:
    for i in range(0, len(buf), page):
        buf[i] = (buf[i] + 1) & 0xFF
    time.sleep(3600)
