"""Step 8 (optional): single-pole op-amps, settling time of h_mu.

Op-amp: opamp_sp (scripts/neuron.py): Aol = 1e5, single pole at GBW/Aol, ideal 0-Ohm output buffer, for U1, U2, U3.
GBW in {1, 10, 100} MHz. Neuron as step 5 case A topology: R1 = 1 Ohm, R2..R8 = R10 = 10 kOhm, C1 = tau/R2, linear f.
Crossbar to 3 ideal visible sources. Two row sums S = R1*sum(xi): xi = [0.4, 0.4, 0.2] (S = 1, the paper's Table 2
assumption A_self = 1) and xi = [0.5, 1.0, 0.25] (S = 1.75, steps 3-5). R9/R10 = S.
Stimulus: b = 0.2 V; g steps at t0 = 5 % of the run from g0 = [0, 0, 0] to g1 = [0.6, 0.3, 0.8] V (edge 1/(1000*GBW)).
  The run starts from the DC operating point with g0 (no uic).
tau = R2*C1 swept as multiples of tau_GBW = 1/(2*pi*GBW) (paper Eq. (54) with A_self = 1).
Settling time t_s(x) = time after t0 after which |h - h_end| <= x*|h_end - h_start| for good; x = 1 % and 0.1 %.
Reference: ideal op-amp, t_s(1 %) = tau*ln(100) = 4.605 tau, t_s(0.1 %) = 6.908 tau.
Small-signal model (my derivation, single-pole op-amps A = w_t/s, w_t = 2 pi GBW, x = s/w_t, R3..R8 equal, k = S):
  U1 closed loop H1 = 1/(1+(1+S)x), U2 H2 = 1/(1+(1+S)x), U3 (noise gain 3) H3 = 1/(1+3x);
  the self-term cancels only where H2 = 1, leaving the loop term (1+S) H1 (H2-1) H3. Characteristic equation:
  (1 + s tau) (1 + (1+S) x)^2 (1 + 3 x) + (1+S)^2 x = 0.  tau_dom = -1/Re(slowest root) is compared with the fitted tail.
"""
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import run, read_wrdata, OUT, FIG
from neuron import neuron, xres, OPAMP_SP

GBWS = [1e6, 10e6, 100e6]
XIS = {"S1.00": np.array([0.4, 0.4, 0.2]), "S1.75": np.array([0.5, 1.0, 0.25])}
KTAU = [0.3, 1, 2, 3, 5, 10, 20, 50]
B = 0.2; G0 = np.zeros(3); G1 = np.array([0.6, 0.3, 0.8]); R2 = 10e3


def settle(t, h, t0, x):
    hs, he = h[np.searchsorted(t, t0) - 1], h[-1]
    bad = np.nonzero(np.abs(h - he) > x * abs(he - hs))[0]
    return (t[bad[-1] + 1] - t0) if len(bad) and bad[-1] + 1 < len(t) else np.nan


rows = []; curves = {}
for sname, xi in XIS.items():
    S = xi.sum()
    for gbw in GBWS:
        tg = 1 / (2 * np.pi * gbw)
        for k in KTAU:
            tau = k * tg; C1 = tau / R2
            t_end = 40 * tau + 200 * tg; t0 = 0.05 * t_end; tr = 1 / (1000 * gbw)
            tag = f"step8_{sname}_G{gbw/1e6:g}M_k{k:g}"
            net = f"* {tag}: GBW={gbw:g} tau={tau:g} S={S}\n" + OPAMP_SP
            for i in range(3):
                net += f"Vg{i+1} g{i+1} 0 PWL(0 {G0[i]} {t0:.6g} {G0[i]} {t0+tr:.6g} {G1[i]})\n"
                net += xres("f1", f"g{i+1}", 1 / xi[i], f"h1_{i+1}")
            net += neuron("h1", "f1", S, B, R1=1.0, C1=C1, f="lin", opamp="opamp_sp", oparams=f"Aol=1e5 GBW={gbw:g}")
            fn = f"{OUT}/{tag}.txt"
            net += f".options reltol=1e-5\n.control\ntran {t_end/20000:.4g} {t_end:.6g} 0 {t_end/20000:.4g}\nwrdata {fn} v(h_h1) v(d_h1) v(f1)\n.endc\n.end\n"
            run("step8", tag, net, log=False)
            d = read_wrdata(fn, ["h", "d", "f"]); t, h = d["x"], d["h"]
            hs, he = h[np.searchsorted(t, t0) - 1], h[-1]
            ovs = (h[t > t0].max() - he) / (he - hs) if he > hs else np.nan
            ts1, ts01 = settle(t, h, t0, 0.01), settle(t, h, t0, 0.001)
            target = (xi * G1).sum() + B
            e = np.abs(h - he) / abs(he - hs); sel = (t > t0) & (e < 1e-2) & (e > 1e-4)
            tail = -1 / np.polyfit(t[sel], np.log(e[sel]), 1)[0]
            wt = 2 * np.pi * gbw; a = 1 + S                       # polynomial in s
            P = np.polymul(np.polymul([tau, 1], np.polymul([a / wt, 1], [a / wt, 1])), [3 / wt, 1])
            P = np.polyadd(P, [a * a / wt, 0])
            tdom = -1 / max(np.real(np.roots(P)))
            rows.append((sname, gbw, k, tau, ts1, ts01, ts1 / tau, ovs, he, target, tail, tdom))
            curves[(sname, gbw, k)] = ((t - t0) / tau, (h - hs) / (target - hs))

with open(f"{OUT}/step8_summary.txt", "w") as fo:
    fo.write("S      GBW[MHz] tau/tauGBW  tau[ns]     ts1%[ns]     ts0.1%[ns]   ts1%/tau  overshoot  h_end[V]  target[V]  tail_fit[ns]  tau_dom_model[ns]\n")
    for r in rows:
        fo.write(f"{r[0]}  {r[1]/1e6:6g}   {r[2]:6g}  {r[3]*1e9:10.3f}  {r[4]*1e9:11.3f}  {r[5]*1e9:11.3f}  {r[6]:7.3f}  {r[7]:+.3e}  {r[8]:.5f}  {r[9]:.5f}  {r[10]*1e9:10.3f}    {r[11]*1e9:10.3f}\n")
    fo.write("ideal op-amp: ts1%/tau = 4.605, ts0.1%/tau = 6.908\n")
print(open(f"{OUT}/step8_summary.txt").read())

fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
for sname, ls in [("S1.00", "-"), ("S1.75", "--")]:
    for gbw, c in zip(GBWS, ["tab:blue", "tab:orange", "tab:green"]):
        rr = [r for r in rows if r[0] == sname and r[1] == gbw]
        ax[0].loglog([r[3] * 1e9 for r in rr], [r[4] * 1e9 for r in rr], ls, marker="o", color=c, label=f"GBW {gbw/1e6:g} MHz, {sname}")
        ax[1].semilogx([r[2] for r in rr], [r[6] for r in rr], ls, marker="o", color=c, label=f"GBW {gbw/1e6:g} MHz, {sname}")
tt = np.logspace(-1, 5, 10)
ax[0].loglog(tt, 4.605 * tt, "k:", lw=1, label="ideal op-amp 4.6 tau")
ax[0].set_xlabel("tau = R2 C1 [ns]"); ax[0].set_ylabel("1 % settling time of h [ns]"); ax[0].legend(fontsize=7)
ax[1].axhline(4.605, color="k", ls=":", lw=1); ax[1].set_xlabel("tau / tau_GBW  (tau_GBW = 1/(2 pi GBW))")
ax[1].set_ylabel("t_s(1 %) / tau"); ax[1].legend(fontsize=7); ax[1].set_title("normalized: all GBW coincide")
for k in [1, 3, 10, 50]:
    x, y = curves[("S1.75", 10e6, k)]; ax[2].plot(x, y, label=f"tau = {k:g} tau_GBW")
x = np.linspace(0, 10, 200); ax[2].plot(x, 1 - np.exp(-x), "k:", label="ideal 1 - exp(-t/tau)")
ax[2].set_xlim(-0.5, 10); ax[2].set_xlabel("(t - t0)/tau"); ax[2].set_ylabel("normalized h")
ax[2].set_title("step response, GBW 10 MHz, S = 1.75"); ax[2].legend(fontsize=7)
for a_ in ax: a_.grid(alpha=.3, which="both")
fig.tight_layout(); fig.savefig(f"{FIG}/step8_gbw.png", dpi=120)
