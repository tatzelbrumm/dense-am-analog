"""Step 4: check C3 by sweeping R9/R10 = (1+eps)*R1*sum(xi), eps in {-10,-5,-1,0,+1,+5,+10} %.

Same neuron as step 3 (R1 = 1 Ohm, R2..R8 = 10 kOhm, C1 = 10 uF, xi = [0.5, 1, 0.25] S), but constant visible lines
g = [0.6, 0.3, 0.8] V, b = 0.2 V -> sum xi g + b = 1.0 V. R10 = 10 kOhm fixed, R9 = (1+eps)*1.75*10 kOhm.
Prediction from Eq. (28) with equal R3..R8 and k = R9/R10 = (1+eps)*S, S = R1*sum(xi):
  R2 C1 dh/dt = sum xi g + b + eps*S*f(h) - h
  lin : h* = (sum xi g + b)/(1 - eps*S),  tau_eff = R2 C1/(1 - eps*S)
  tanh: h* solves h = (sum xi g + b) + eps*S*tanh(h)
"""
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import run, read_wrdata, OUT, FIG
from neuron import neuron, xres, OPAMP_IDEAL

XI = np.array([0.5, 1.0, 0.25]); R1 = 1.0; B = 0.2; G = np.array([0.6, 0.3, 0.8]); TAU = 10e3 * 10e-6
S = R1 * XI.sum(); TARGET = (XI * G).sum() + B
EPS = [-0.10, -0.05, -0.01, 0.0, 0.01, 0.05, 0.10]
rows = []; curves = {}
for fname, f in [("lin", "lin"), ("tanh", "tanh({h})")]:
    for e in EPS:
        tag = f"step4_{fname}_{'m' if e < 0 else 'p'}{abs(e)*100:04.1f}"
        net = f"* step4 C3 sweep eps={e:+.2f} activation {fname}\n" + OPAMP_IDEAL
        for i in range(3):
            net += f"Vg{i+1} g{i+1} 0 {G[i]}\n" + xres("f1", f"g{i+1}", 1 / XI[i], f"h1_{i+1}")
        net += neuron("h1", "f1", (1 + e) * S, B, R1=R1, f=f)
        fn = f"{OUT}/{tag}.txt"
        net += (f".ic v(h_h1)=0\n.control\ntran 0.5m 1.5\nwrdata {fn} v(h_h1)\n"
                f"op\nprint v(h_h1) > {OUT}/{tag}_op.txt\n.endc\n.end\n")
        run("step4", tag, net)
        d = read_wrdata(fn, ["h"]); t, h = d["x"], d["h"]
        h_op = float(open(f"{OUT}/{tag}_op.txt").read().split("=")[-1])
        # tau fit: ln(1 - h/h_final) vs t over 0.05*tau .. 5*tau (linear least squares)
        hf = h[-1]; sel = (t > 0.005) & (t < 0.5) & (np.abs(1 - h / hf) > 1e-4)
        tau_fit = -1 / np.polyfit(t[sel], np.log(np.abs(1 - h[sel] / hf)), 1)[0]
        if fname == "lin":
            h_pred = TARGET / (1 - e * S); tau_pred = TAU / (1 - e * S)
        else:
            hp = TARGET
            for _ in range(200): hp = TARGET + e * S * np.tanh(hp)
            h_pred = hp; tau_pred = TAU / (1 - e * S * (1 - np.tanh(hp) ** 2))  # small-signal near h*
        rows.append((fname, e, (1 + e) * S, h_op, h[-1], h_pred, (h_op - TARGET) / TARGET, tau_fit, tau_pred))
        curves[(fname, e)] = (t, h)

with open(f"{OUT}/step4_summary.txt", "w") as fo:
    fo.write(f"S = R1*sum(xi) = {S}, target sum xi g + b = {TARGET} V, R2*C1 = {TAU} s\n")
    fo.write("act  eps    R9/R10   h*_op[V]   h(1.5s)[V]  h*_pred[V]  (h*-target)/target  tau_fit[ms]  tau_pred[ms]\n")
    for r in rows:
        fo.write(f"{r[0]:4s} {r[1]:+.2f}  {r[2]:.4f}  {r[3]:.6f}  {r[4]:.6f}   {r[5]:.6f}    {r[6]:+.4%}          "
                 f"{r[7]*1e3:8.3f}     {r[8]*1e3:8.3f}\n")
print(open(f"{OUT}/step4_summary.txt").read())

fig, ax = plt.subplots(1, 3, figsize=(14, 4.2))
cm = plt.cm.coolwarm
for e in EPS:
    t, h = curves[("lin", e)]
    ax[0].plot(t * 1e3, h, color=cm((e + 0.1) / 0.2), label=f"{e:+.0%}")
ax[0].axhline(TARGET, color="k", ls=":", lw=1); ax[0].set_xlabel("t [ms]"); ax[0].set_ylabel("h [V]")
ax[0].set_title("h(t), linear f, R9/R10 = (1+eps) R1 sum xi"); ax[0].legend(fontsize=7, title="eps")
for fname, mk in [("lin", "o"), ("tanh", "s")]:
    rr = [r for r in rows if r[0] == fname]
    ax[1].plot([r[1] * 100 for r in rr], [r[6] * 100 for r in rr], mk, label=f"{fname} sim", ms=7, mfc="none")
    ax[1].plot([r[1] * 100 for r in rr], [(r[5] - TARGET) / TARGET * 100 for r in rr], "-", lw=1, label=f"{fname} prediction")
    ax[2].plot([r[1] * 100 for r in rr], [r[7] * 1e3 for r in rr], mk, label=f"{fname} fit", ms=7, mfc="none")
    ax[2].plot([r[1] * 100 for r in rr], [r[8] * 1e3 for r in rr], "-", lw=1, label=f"{fname} prediction")
ax[1].set_xlabel("eps = R9/R10 error [%]"); ax[1].set_ylabel("fixed-point error of h [%]"); ax[1].legend(fontsize=8)
ax[1].set_title("fixed point vs sum xi g + b = 1.0 V")
ax[2].set_xlabel("eps [%]"); ax[2].set_ylabel("time constant [ms]"); ax[2].legend(fontsize=8)
ax[2].set_title("time constant (R2 C1 = 100 ms)")
for a in ax: a.grid(alpha=0.3)
fig.tight_layout(); fig.savefig(f"{FIG}/step4_c3_sweep.png", dpi=120)
