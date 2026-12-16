"""Step 9 (optional): one hidden neuron with U1-U3 as the SG13G2 transistor-level op-amp, compared with step 8.

Op-amp: scripts/cmos_opamp.py (two-stage Miller, PMOS input, 1.2 V; characterized by step9_char.py: A0 and GBW read from
sims/out/step9_opamp_summary.txt). Node 0 = V_REF; rails vddo = +0.85 V, vsso = -0.35 V.
Neuron impedance level raised for a CMOS op-amp (the paper's 1 Ohm cannot be driven): R1 = 10 kOhm, crossbar R = R1/xi'
with xi' = [0.4, 0.4, 0.2] (S = R1 sum(1/R) = 1, as step 8 case S1.00) -> 25k, 25k, 50k; R2..R8 = R10 = 20 kOhm, R9 = S*R10.
Stimulus = step 8 scaled by 0.25 to stay inside the op-amp's swing: g from 0 to [0.15, 0.075, 0.2] V at t0, b = 0.05 V
-> h target = sum xi' g + b = 0.18 V. tau = R2 C1 = k * tau_GBW, tau_GBW = 1/(2 pi GBW_measured), k = 1, 3, 10, 30.
Three op-amp models in the same neuron: 'cmos' (transistor level), 'sp' (step 8 single-pole model with Aol = A0 and
GBW = measured unity-gain frequency of the op-amp), 'ideal' (VCVS 1e6).
"""
import re, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import run, read_wrdata, OUT, FIG
from neuron import neuron, xres, OPAMP_IDEAL, OPAMP_SP
from cmos_opamp import opamp_cmos, SUPPLY

summ = open(f"{OUT}/step9_opamp_summary.txt").read()
A0 = float(re.search(r"A0 = ([\d.]+)", summ).group(1)); GBW = float(re.search(r"\(GBW\) = ([\d.]+) MHz", summ).group(1)) * 1e6
TG = 1 / (2 * np.pi * GBW)
XI = np.array([0.4, 0.4, 0.2]); R1 = 10e3; RN = 20e3; S = XI.sum()
G1 = 0.25 * np.array([0.6, 0.3, 0.8]); B = 0.05; TARGET = (XI * G1).sum() + B
KS = [1, 3, 10, 30]


def settle(t, h, t0, x):
    hs, he = h[np.searchsorted(t, t0) - 1], h[-1]
    bad = np.nonzero(np.abs(h - he) > x * abs(he - hs))[0]
    return t[bad[-1] + 1] - t0


rows = []; curves = {}
for k in KS:
    tau = k * TG; C1 = tau / RN; t_end = 40 * tau + 400 * TG; t0 = 0.05 * t_end
    for model in ["cmos", "sp", "ideal"]:
        tag = f"step9_neuron_{model}_k{k}"
        net = f"* {tag}: tau = {tau:g} s, op-amp model {model}\n" + SUPPLY
        net += {"cmos": opamp_cmos(), "sp": OPAMP_SP, "ideal": OPAMP_IDEAL}[model]
        op = {"cmos": "opamp_cmos", "sp": "opamp_sp", "ideal": "opamp_ideal"}[model]
        opar = f"Aol={A0:g} GBW={GBW:g}" if model == "sp" else ""
        for i in range(3):
            net += f"Vg{i+1} g{i+1} 0 PWL(0 0 {t0:.6g} 0 {t0 + 0.2e-9:.6g} {G1[i]:g})\n"
            net += xres("f1", f"g{i+1}", R1 / XI[i], f"h1_{i+1}")
        net += neuron("h1", "f1", S, B, R1=R1, Rn=RN, C1=C1, f="lin", opamp=op, oparams=opar)
        fn = f"{OUT}/{tag}.txt"
        net += (f".options reltol=1e-5\n.control\ntran {t_end/20000:.4g} {t_end:.6g} 0 {t_end/20000:.4g}\n"
                f"wrdata {fn} v(h_h1) v(f1) v(m_h1) v(s_h1) v(d_h1)\n.endc\n.end\n")
        run("step9", tag, net, log=False)
        d = read_wrdata(fn, ["h", "f", "m", "s", "d"]); t, h = d["x"], d["h"]
        hs = h[np.searchsorted(t, t0) - 1]
        rows.append((k, tau, model, settle(t, h, t0, 0.01), settle(t, h, t0, 0.001), hs, h[-1], (h[-1] - TARGET) / (TARGET - B),
                     max(d[n].max() for n in "fmsd"), min(d[n].min() for n in "fmsd")))
        curves[(k, model)] = ((t - t0) * 1e9, h)

lines = [f"op-amp: A0 = {A0}, GBW = {GBW/1e6:.2f} MHz, tau_GBW = {TG*1e9:.3f} ns; target h = {TARGET:.4f} V (rel. V_REF), h(0) = b = {B} V",
         "k   tau[ns]  model   ts1%[ns]   ts0.1%[ns]   h_start[V]  h_end[V]   (h_end - target)/step   max node V  min node V"]
for r in rows:
    lines.append(f"{r[0]:<3d} {r[1]*1e9:7.2f}  {r[2]:6s} {r[3]*1e9:9.1f}  {r[4]*1e9:10.1f}   {r[5]:+.5f}   {r[6]:+.5f}   {r[7]:+.3%}"
                 f"               {r[8]:+.3f}     {r[9]:+.3f}")
open(f"{OUT}/step9_summary.txt", "w").write("\n".join(lines) + "\n"); print("\n".join(lines))

fig, ax = plt.subplots(1, len(KS), figsize=(16, 4))
for j, k in enumerate(KS):
    for model, st in [("cmos", "-"), ("sp", "--"), ("ideal", ":")]:
        x, h = curves[(k, model)]; ax[j].plot(x, h, st, lw=2 if model == "cmos" else 1.3, label=model)
    ax[j].axhline(TARGET, color="gray", lw=0.6); ax[j].set_xlim(-0.05 * x.max(), x.max() * 0.6)
    ax[j].set_title(f"tau = {k} tau_GBW = {k*TG*1e9:.1f} ns", fontsize=10); ax[j].set_xlabel("t - t0 [ns]")
    ax[j].set_ylabel("h [V rel. V_REF]"); ax[j].grid(alpha=.3); ax[j].legend(fontsize=8)
fig.suptitle(f"Step 9: neuron with SG13G2 op-amps (A0 = {20*np.log10(A0):.1f} dB, GBW = {GBW/1e6:.1f} MHz) vs single-pole model vs ideal")
fig.tight_layout(); fig.savefig(f"{FIG}/step9_neuron.png", dpi=120)
