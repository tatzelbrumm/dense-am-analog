"""Step 5: check C4, R2 C1 dh/dt = sum_i xi_i g_i + b - h.

Visible lines are piecewise-constant ideal sources: segment 1 (0 <= t < 1 s) g = [0.6, 0.3, 0.8] V,
segment 2 (t >= 1 s) g = [-0.2, 0.5, 0.4] V (1 us transitions). b = 0.2 V. xi = [0.5, 1, 0.25] S (R = 2, 1, 4 Ohm).
Cases (all ideal op-amps, R3..R8 = 10 kOhm, R10 = 10 kOhm, R9 = R10 * R1 * sum(xi)):
  A  R1 = 1 Ohm, R2 = 10 kOhm, C1 = 10 uF  (tau 100 ms), f linear
  B  as A, f = tanh
  C  R1 = 1 Ohm, R2 = 47 kOhm, C1 = 1 uF   (tau 47 ms), f linear   (R2 is not part of the equal-R condition)
  D  R1 = 2 Ohm, R2 = 10 kOhm, C1 = 10 uF, R9/R10 = 2*sum(xi) = 3.5, f linear (tests the R1 normalization of xi)
Fit per segment: h(t) = h_inf + A exp(-(t - t0)/tau); for each tau (golden-section search) h_inf and A by linear LS.
"""
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import run, read_wrdata, OUT, FIG
from neuron import neuron, xres, OPAMP_IDEAL

XI = np.array([0.5, 1.0, 0.25]); B = 0.2
G1 = np.array([0.6, 0.3, 0.8]); G2 = np.array([-0.2, 0.5, 0.4]); TSW = 1.0
CASES = {"A": dict(R1=1.0, R2=10e3, C1=10e-6, f="lin"), "B": dict(R1=1.0, R2=10e3, C1=10e-6, f="tanh({h})"),
         "C": dict(R1=1.0, R2=47e3, C1=1e-6, f="lin"), "D": dict(R1=2.0, R2=10e3, C1=10e-6, f="lin")}


def fit_exp(t, h):
    t = t - t[0]
    def lsq(tau):
        M = np.vstack([np.ones_like(t), np.exp(-t / tau)]).T
        c, *_ = np.linalg.lstsq(M, h, rcond=None)
        return np.sum((M @ c - h) ** 2), c
    a, b = 1e-3, 1.0; gr = (np.sqrt(5) - 1) / 2
    for _ in range(100):
        c1, c2 = b - gr * (b - a), a + gr * (b - a)
        if lsq(c1)[0] < lsq(c2)[0]: b = c2
        else: a = c1
    tau = (a + b) / 2; err, c = lsq(tau)
    return tau, c[0], np.sqrt(err / len(t))


rows = []; curves = {}
for name, p in CASES.items():
    S = p["R1"] * XI.sum()
    net = f"* step5 C4 case {name}: {p}\n" + OPAMP_IDEAL
    for i in range(3):
        net += f"Vg{i+1} g{i+1} 0 PWL(0 {G1[i]} {TSW} {G1[i]} {TSW+1e-6} {G2[i]})\n"
        net += xres("f1", f"g{i+1}", 1 / XI[i], f"h1_{i+1}")
    net += neuron("h1", "f1", S, B, R1=p["R1"], C1=p["C1"], f=p["f"]).replace(
        f"R2_h1 d_h1 h_h1 10000", f"R2_h1 d_h1 h_h1 {p['R2']:g}")
    fn = f"{OUT}/step5_{name}.txt"
    net += f".ic v(h_h1)=0\n.options reltol=1e-6\n.control\ntran 0.2m 2 0 0.2m\nwrdata {fn} v(h_h1)\n.endc\n.end\n"
    assert f"R2_h1 d_h1 h_h1 {p['R2']:g}" in net
    run("step5", f"step5_{name}", net)
    d = read_wrdata(fn, ["h"]); t, h = d["x"], d["h"]
    curves[name] = (t, h)
    tau_n = p["R2"] * p["C1"]
    for seg, (lo, hi, g) in enumerate([(0.0, TSW, G1), (TSW + 2e-6, 2.0, G2)], 1):
        sel = (t >= lo) & (t <= hi)
        tau, hinf, rms = fit_exp(t[sel], h[sel])
        pred_paper = (XI * g).sum() + B                 # paper: xi = 1/R in S, no R1
        pred_r1 = (p["R1"] * XI * g).sum() + B          # with R1 normalization: weight = R1/R
        rows.append((name, seg, p["R1"], p["R2"], p["C1"], p["f"], tau_n, tau, h[sel][-1], hinf, pred_paper, pred_r1, rms))

with open(f"{OUT}/step5_summary.txt", "w") as fo:
    fo.write("case seg R1  R2[k] C1[uF] f        R2C1[ms] tau_fit[ms] tau_err   h_end[V]   h_inf_fit[V] "
             "sum(xi g)+b[V] sum(R1 xi g)+b[V] fit_rms[V]\n")
    for r in rows:
        fo.write(f"{r[0]:4s} {r[1]:3d} {r[2]:3.0f} {r[3]/1e3:5.0f} {r[4]*1e6:6.0f} {r[5]:8s} {r[6]*1e3:8.3f} {r[7]*1e3:10.4f} "
                 f"{(r[7]-r[6])/r[6]:+.2e}  {r[8]:9.6f}  {r[9]:9.6f}     {r[10]:9.6f}      {r[11]:9.6f}       {r[12]:.1e}\n")
print(open(f"{OUT}/step5_summary.txt").read())

fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
for name, (t, h) in curves.items():
    p = CASES[name]
    ax[0].plot(t, h, label=f"{name}: R1={p['R1']:g}, R2C1={p['R2']*p['C1']*1e3:.0f} ms, f={p['f']}")
for name in CASES:
    for r in [r for r in rows if r[0] == name]:
        ax[0].axhline(r[11], color="gray", lw=0.6, ls=":")
ax[0].set_xlabel("t [s]"); ax[0].set_ylabel("h [V]"); ax[0].legend(fontsize=7); ax[0].grid(alpha=.3)
ax[0].set_title("h(t); dotted: sum(R1 xi g) + b per segment")
lab = [f"{r[0]}{r[1]}" for r in rows]; x = np.arange(len(rows))
ax[1].bar(x - 0.2, [(r[7] - r[6]) / r[6] * 1e6 for r in rows], 0.4, label="(tau_fit - R2C1)/R2C1 [ppm]")
ax[1].bar(x + 0.2, [(r[9] - r[11]) * 1e6 for r in rows], 0.4, label="h_inf_fit - (sum R1 xi g + b) [uV]")
ax[1].set_xticks(x); ax[1].set_xticklabels(lab); ax[1].legend(fontsize=8); ax[1].grid(alpha=.3)
ax[1].set_title("C4 residuals per case/segment")
fig.tight_layout(); fig.savefig(f"{FIG}/step5_c4.png", dpi=120)
