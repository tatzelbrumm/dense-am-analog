"""Step 3: check C1 (U1 holds line at f(h); m = f - R1*J) and C2 (J = sum_i xi_i (g_i - f)).

Testbench (all values chosen here, logged in LOG.md):
  one hidden neuron (tag h1, line node f1), Fig. 7 with ideal op-amps, R1 = 1 Ohm, R2..R8 = 10 kOhm, C1 = 10 uF.
  3 visible lines g1..g3 = ideal sinusoidal voltage sources (a visible neuron holds its line at g_i, so an ideal
  source is the hidden neuron's exact view of it). Crossbar xi = [0.5, 1.0, 0.25] S -> R = 2, 1, 4 Ohm.
  R9/R10 = R1*sum(xi) = 1.75. b = 0.2 V. h(0) = 0. Two activations: linear (wire, as the paper's netlist) and tanh.
"""
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import run, read_wrdata, OUT, FIG
from neuron import neuron, xres, OPAMP_IDEAL

XI = np.array([0.5, 1.0, 0.25]); R1 = 1.0; B = 0.2
G_SIN = [(0.6, 0.3, 3.0), (0.3, 0.4, 7.0), (0.8, 0.2, 11.0)]   # (offset V, amplitude V, freq Hz)
K = R1 * XI.sum()
res = {}
for fname, f in [("lin", "lin"), ("tanh", "tanh({h})")]:
    net = f"* step3 C1/C2 testbench, activation {fname}\n" + OPAMP_IDEAL
    for i, (o, a, fr) in enumerate(G_SIN, 1):
        net += f"Vg{i} g{i} 0 SIN({o} {a} {fr})\n"
        net += xres("f1", f"g{i}", 1 / XI[i - 1], f"h1_{i}")
    net += neuron("h1", "f1", K, B, R1=R1, f=f)
    names = ["v(f1)", "v(a_h1)", "v(h_h1)", "v(m_h1)", "i(VR1_h1)"] + [f"i(Vx_f1_h1_{i})" for i in (1, 2, 3)] \
            + [f"v(g{i})" for i in (1, 2, 3)]
    fn = f"{OUT}/step3_{fname}.txt"
    net += f".ic v(h_h1)=0\n.control\ntran 0.5m 1\nwrdata {fn} {' '.join(names)}\n.endc\n.end\n"
    run("step3", f"step3_{fname}", net)
    d = read_wrdata(fn, names)
    t = d["x"]; fL = d["v(f1)"]; m = d["v(m_h1)"]
    J_R1 = d["i(VR1_h1)"]                                  # current f1 -> R1 -> m (paper's J)
    J_x = sum(d[f"i(Vx_f1_h1_{i})"] for i in (1, 2, 3))   # total current crossbar -> f1 line
    g = np.vstack([d[f"v(g{i})"] for i in (1, 2, 3)])
    J_formula = (XI[:, None] * (g - fL[None, :])).sum(0)
    r = dict(t=t, line_minus_fh=fL - d["v(a_h1)"], m=m, m_formula=fL - R1 * J_R1,
             J_R1=J_R1, J_x=J_x, J_formula=J_formula)
    res[fname] = r
    with open(f"{OUT}/step3_{fname}_summary.txt", "w") as fo:
        fo.write(f"activation {fname}, {len(t)} time points, t = 0..1 s\n")
        fo.write(f"max|v(f1) - f(h)|            = {np.abs(r['line_minus_fh']).max():.3e} V\n")
        fo.write(f"max|m - (f - R1*J_R1)|        = {np.abs(m - r['m_formula']).max():.3e} V\n")
        fo.write(f"max|J_R1 - J_crossbar|        = {np.abs(J_R1 - J_x).max():.3e} A   (KCL at U1-: input current)\n")
        fo.write(f"max|J_R1 - sum xi(g - f)|     = {np.abs(J_R1 - J_formula).max():.3e} A\n")
        fo.write(f"range J_R1                    = [{J_R1.min():.4f}, {J_R1.max():.4f}] A\n")
        fo.write(f"range m                       = [{m.min():.4f}, {m.max():.4f}] V\n")
        fo.write(f"range f line                  = [{fL.min():.4f}, {fL.max():.4f}] V\n")
    print(open(f"{OUT}/step3_{fname}_summary.txt").read())

fig, ax = plt.subplots(3, 2, figsize=(11, 8), sharex=True)
for c, fname in enumerate(["lin", "tanh"]):
    r = res[fname]; t = r["t"]
    ax[0, c].plot(t, r["m"], label="m (simulated)", lw=2)
    ax[0, c].plot(t, r["m_formula"], "--", label="f - R1*J", lw=1.2)
    ax[0, c].set_ylabel("V"); ax[0, c].legend(fontsize=8); ax[0, c].set_title(f"activation: {fname}")
    ax[1, c].plot(t, r["J_R1"], lw=2, label="J through R1 (sim)")
    ax[1, c].plot(t, r["J_formula"], "--", lw=1.2, label="sum xi (g - f)")
    ax[1, c].set_ylabel("A"); ax[1, c].legend(fontsize=8)
    ax[2, c].semilogy(t, np.abs(r["line_minus_fh"]) + 1e-18, label="|v(line) - f(h)|  [V]")
    ax[2, c].semilogy(t, np.abs(r["m"] - r["m_formula"]) + 1e-18, label="|m - (f - R1 J)|  [V]")
    ax[2, c].semilogy(t, np.abs(r["J_R1"] - r["J_formula"]) + 1e-18, label="|J - sum xi(g-f)|  [A]")
    ax[2, c].set_ylabel("residual"); ax[2, c].set_xlabel("t [s]"); ax[2, c].legend(fontsize=7)
fig.suptitle("C1/C2: single hidden neuron, ideal op-amps (gain 1e6), xi = [0.5, 1, 0.25] S, R1 = 1 Ohm")
fig.tight_layout(); fig.savefig(f"{FIG}/step3_c1_c2.png", dpi=120)
