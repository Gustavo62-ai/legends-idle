"""Recalcula o SHA512 dos patches de commit do GitHub numa porta do overlay (gerados com git format-patch)."""
import re, subprocess, sys, hashlib, os
port = sys.argv[1]
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vcpkg-overlay", port, "portfile.cmake")
s = open(p).read()
for m in re.finditer(r"URLS\s+(https://github.com/([^/]+)/([^/]+)/commit/([0-9a-f]+)\.patch\S*)(.*?)SHA512\s+([0-9a-f]+)", s, re.S):
    url, o, r, c, _, old = m.groups()
    cache = os.path.expanduser(f"~/.gitcache/{o}__{r}")
    if not os.path.isdir(cache):
        subprocess.run(["git", "clone", "-q", "--bare", "--filter=blob:none", f"https://github.com/{o}/{r}.git", cache], check=True)
    data = subprocess.run(["git", "-C", cache, "format-patch", "-1", "--stdout", "--full-index", "--no-signature", c], check=True, capture_output=True).stdout
    new = hashlib.sha512(data).hexdigest()
    s = s.replace(old, new)
    print(c[:10], "same" if old == new else "replaced")
open(p, "w").write(s)
