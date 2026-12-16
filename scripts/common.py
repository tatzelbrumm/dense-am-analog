"""Shared helpers: write a netlist, run ngspice in batch mode, read wrdata output.

All simulation directories get a copy of the PDK .spiceinit (TASK.md step 0).
"""
import os, shutil, subprocess
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "sims", "out")
FIG = os.path.join(ROOT, "report", "fig")
SPICEINIT = os.path.join(os.environ.get("PDK_ROOT", "/foss/pdks"), os.environ.get("PDK", "ihp-sg13g2"),
                         "libs.tech", "ngspice", ".spiceinit")
os.makedirs(OUT, exist_ok=True)
os.makedirs(FIG, exist_ok=True)

K_B = 1.380649e-23
Q_E = 1.602176634e-19


def vt(temp_c):
    """Thermal voltage kT/q in V at temp_c degC (T = temp_c + 273.15 K)."""
    return K_B * (temp_c + 273.15) / Q_E


def run(simdir, name, netlist, log=True):
    """Write <simdir>/<name>.cir, copy .spiceinit into simdir, run `ngspice -b <name>.cir` there.
    Returns stdout+stderr. Raises on non-zero exit or on 'Error' in output."""
    simdir = os.path.join(ROOT, "sims", simdir)
    os.makedirs(simdir, exist_ok=True)
    shutil.copy(SPICEINIT, os.path.join(simdir, ".spiceinit"))
    cir = os.path.join(simdir, name + ".cir")
    with open(cir, "w") as f:
        f.write(netlist)
    p = subprocess.run(["ngspice", "-b", name + ".cir"], cwd=simdir, capture_output=True, text=True)
    txt = p.stdout + p.stderr
    if log:
        with open(os.path.join(OUT, name + ".log"), "w") as f:
            f.write(txt)
    bad = [l for l in txt.splitlines() if l.lower().startswith("error") or "simulation interrupted" in l.lower()]
    if p.returncode != 0 or bad:
        raise RuntimeError(f"ngspice failed for {cir}:\n" + "\n".join(bad) + "\n" + txt[-3000:])
    return txt


def read_wrdata(path, names):
    """ngspice `wrdata` writes (x, y1, x, y2, ...) column pairs. Return dict name->array plus 'x'."""
    a = np.loadtxt(path, ndmin=2)
    d = {"x": a[:, 0]}
    for i, n in enumerate(names):
        d[n] = a[:, 2 * i + 1]
    return d
