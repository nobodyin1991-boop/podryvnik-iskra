#!/bin/bash
# Copy the finished build products into ../a for the page.
cd "$(dirname "$0")"; python3 meta.py; mkdir -p ../a; python3 seam.py; cp -u $OUT/web/p_*.jpg ../a/ 2>/dev/null
for p in 'g_*.json' 'g_*.bin' 'lm_*.webp' 'tx_*.jpg' 'el_*.jpg' 'plan_*.webp' 'doll_*.webp' 'd_*.bin' ext.json units.json sky.jpg clouds.webp; do cp -u $OUT/$p ../a/ 2>/dev/null; done; du -sh ../a
