"""Binary geometry and depth -> gzip + base64 inside a JSON string, so that every host serves it as plain data."""
import base64, glob, gzip, json, os
OUT = os.environ['OUT']; A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'a')
for f in glob.glob(OUT + '/g_*.bin') + glob.glob(OUT + '/d_*.bin'):
    o = os.path.join(A, os.path.basename(f)[:-4] + '.b.json')
    if os.path.exists(o) and os.path.getmtime(o) > os.path.getmtime(f): continue
    json.dump(base64.b64encode(gzip.compress(open(f, 'rb').read(), 9, mtime=0)).decode(), open(o, 'w'))
