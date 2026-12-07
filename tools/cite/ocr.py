import os, subprocess
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SRC = ROOT + "/data/txt/Hegel, GWF. 1801 The Difference Between Fichte's and Schelling's System of Philosophy.pdf"
OUT = ROOT + "/work/cite/ocr"
os.makedirs(OUT, exist_ok=True)
for p in range(1, 250):
    txt = os.path.join(OUT, f"{p:03d}.txt")
    if os.path.exists(txt): continue
    base = os.path.join(OUT, "page")
    subprocess.run(["pdftoppm", "-r", "200", "-gray", "-f", str(p), "-l", str(p), "-png", "-singlefile", SRC, base], check=True)
    r = subprocess.run(["tesseract", base + ".png", "-"], capture_output=True, text=True, env=dict(os.environ, OMP_THREAD_LIMIT="1"))
    open(txt, "w").write(r.stdout)
    os.remove(base + ".png")
open(os.path.join(OUT, "DONE"), "w").write("done")
