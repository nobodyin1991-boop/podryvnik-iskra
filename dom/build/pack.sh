#!/bin/bash
# Copy the finished build products into ../a for the page.
cd "$(dirname "$0")"; python3 meta.py; mkdir -p ../a; python3 seam.py; python3 b64.py; cp -u $OUT/web/p_*.jpg ../a/ 2>/dev/null
for p in 'g_*.json' 'lm_*.webp' 'tx_*.jpg' 'el_*.jpg' 'plan_*.webp' 'doll_*.webp' ext.json units.json sky.jpg clouds.webp; do cp -u $OUT/$p ../a/ 2>/dev/null; done; du -sh ../a
