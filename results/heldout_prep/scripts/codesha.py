"""Freeze hash method (experiments/validate.py code_sha, re-implemented): sha256 over sorted experiments/**/*.py, each file
contributing its path relative to the repository root (UTF-8) then its raw bytes; files under /pilot/ and __pycache__ excluded."""
import glob, hashlib, os, sys
root = sys.argv[1]
h = hashlib.sha256(); n = 0
for f in sorted(glob.glob(os.path.join(root, "experiments/**/*.py"), recursive=True)):
    if "/pilot/" in f or "__pycache__" in f:
        continue
    h.update(os.path.relpath(f, root).encode()); h.update(open(f, "rb").read()); n += 1
print(h.hexdigest(), n, "files")
