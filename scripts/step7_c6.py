"""Step 7: check C6, one resistor serves both directions -> hidden layer sees xi, visible layer sees xi^T.

Network: 3 visible neurons (tags v1..v3, lines g1..g3) and 2 hidden neurons (tags h1, h2, lines f1, f2), each the Fig. 7
neuron with ideal op-amps (builder scripts/neuron.py; a visible neuron's state node is called h_v<i>, i.e. it holds v_i).
Crossbar: one resistor R_mu,i = R1/xi_mu,i between line f_mu and line g_i, with a 0 V ammeter at EACH end:
  i(Vx_f<mu>_x<mu><i>) = current into the hidden line,  i(Vx_g<i>_x<mu><i>) = current into the visible line.
Values (chosen here): R1 = 1 Ohm, R2..R8 = 10 kOhm, R10 = 10 kOhm; R9/R10 = R1 * (row sum) for hidden, R1 * (column sum) for visible.
  xi = [[0.8, 0.3, 0.5], [0.2, 0.9, 0.4]] S.  tau_v = R2*C1 = 10 kOhm * 10 uF = 100 ms, tau_h = 10 kOhm * 2 uF = 20 ms.
  g_i = v_i (linear visible, as in the paper's XOR), f = softmax(beta h) with beta = 4 1/V (ideal B-sources).
  a = [0.1, -0.2, 0.0] V (visible biases), b = [0.0, 0.1] V (hidden biases).
Run R (relaxation): v(0) = [1.0, -0.5, 0.3] V, h(0) = [0.2, -0.3] V, constant biases, 0..1 s. Compared with a Python RK4
  integration of  tau_v dv/dt = xi^T f + a - v,  tau_h dh/dt = xi g + b - h,  and the DenseAM energy
  E = sum_i (v_i - a_i) g_i - L_v + sum_mu (h_mu - b_mu) f_mu - L_h - f^T xi g,  L_v = 1/2 sum v^2,  L_h = (1/beta) log sum exp(beta h)
  (Krotov & Hopfield 2021 form; dE/dt <= 0 needs symmetric weights).
Run X (excited): same network, biases a_i, b_mu replaced by sinusoids (distinct frequencies), so the line voltages span 5
  independent directions; from each side the weight matrix is recovered by least squares:
  hidden side  J_mu = sum_i W^h_mu,i (g_i - f_mu);  visible side  J_i = sum_mu W^v_i,mu (f_mu - g_i).
"""
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import run, read_wrdata, OUT, FIG
from neuron import neuron, xres, OPAMP_IDEAL

XI = np.array([[0.8, 0.3, 0.5], [0.2, 0.9, 0.4]]); NH, NV = XI.shape
R1 = 1.0; BETA = 4.0; A = np.array([0.1, -0.2, 0.0]); B = np.array([0.0, 0.1])
CV, CH = 10e-6, 2e-6; TV, TH = 10e3 * CV, 10e3 * CH
V0 = np.array([1.0, -0.5, 0.3]); H0 = np.array([0.2, -0.3])


def softmax_expr(mu):
    den = "+".join(f"exp({BETA}*v(h_h{n+1}))" for n in range(NH))
    return f"exp({BETA}*v(h_h{mu}))/({den})"


def network(name, excite=False):
    s = f"* step7 network {name}: {NV} visible x {NH} hidden, xi = {XI.tolist()}\n" + OPAMP_IDEAL
    for mu in range(NH):
        for i in range(NV):
            s += xres(f"f{mu+1}", f"g{i+1}", R1 / XI[mu, i], f"x{mu+1}{i+1}")
    for i in range(NV):
        s += neuron(f"v{i+1}", f"g{i+1}", R1 * XI[:, i].sum(), A[i], R1=R1, C1=CV, f="lin")
    for mu in range(NH):
        s += neuron(f"h{mu+1}", f"f{mu+1}", R1 * XI[mu].sum(), B[mu], R1=R1, C1=CH, f=softmax_expr(mu + 1))
    if excite:   # replace DC bias sources by sinusoids: offset = original bias, amplitude 0.6 V, distinct frequencies
        fr = {"v1": 3.1, "v2": 5.3, "v3": 7.7, "h1": 11.3, "h2": 17.9}
        for t, f_ in fr.items():
            bias = A[int(t[1]) - 1] if t[0] == "v" else B[int(t[1]) - 1]
            s = s.replace(f"Vb_{t} bs_{t} 0 {bias:g}\n", f"Vb_{t} bs_{t} 0 SIN({bias:g} 0.6 {f_})\n")
            assert f"SIN({bias:g} 0.6 {f_})" in s
    ic = " ".join([f"v(h_v{i+1})={V0[i]}" for i in range(NV)] + [f"v(h_h{m+1})={H0[m]}" for m in range(NH)])
    vec = [f"v(h_v{i+1})" for i in range(NV)] + [f"v(h_h{m+1})" for m in range(NH)] + \
          [f"v(g{i+1})" for i in range(NV)] + [f"v(f{m+1})" for m in range(NH)] + \
          [f"i(VR1_v{i+1})" for i in range(NV)] + [f"i(VR1_h{m+1})" for m in range(NH)] + \
          [f"i(Vx_f{m+1}_x{m+1}{i+1})" for m in range(NH) for i in range(NV)] + \
          [f"i(Vx_g{i+1}_x{m+1}{i+1})" for m in range(NH) for i in range(NV)]
    fn = f"{OUT}/step7_{name}.txt"
    s += f".ic {ic}\n.options reltol=1e-6\n.control\ntran 0.2m 1 0 0.2m\nwrdata {fn} {' '.join(vec)}\n.endc\n.end\n"
    run("step7", f"step7_{name}", s)
    return read_wrdata(fn, vec)


def sm(h):
    e = np.exp(BETA * (h - h.max())); return e / e.sum()


def rk4(t):
    def rhs(y):
        v, h = y[:NV], y[NV:]
        return np.concatenate([(XI.T @ sm(h) + A - v) / TV, (XI @ v + B - h) / TH])
    y = np.concatenate([V0, H0]); out = [y]; dt = 1e-5; tt = 0.0; k = 1
    while k < len(t):
        while tt + dt <= t[k] + 1e-15:
            k1 = rhs(y); k2 = rhs(y + dt / 2 * k1); k3 = rhs(y + dt / 2 * k2); k4 = rhs(y + dt * k3)
            y = y + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4); tt += dt
        if t[k] > tt:   # partial step to land exactly on t[k]
            d = t[k] - tt; k1 = rhs(y); k2 = rhs(y + d / 2 * k1); k3 = rhs(y + d / 2 * k2); k4 = rhs(y + d * k3)
            yk = y + d / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        else:
            yk = y
        out.append(yk); k += 1
    return np.array(out)


def energy(v, h):
    g, f = v, sm(h)
    Lv = 0.5 * (v ** 2).sum(); Lh = h.max() + np.log(np.exp(BETA * (h - h.max())).sum()) / BETA
    return (v - A) @ g - Lv + (h - B) @ f - Lh - f @ XI @ g


lines = []
def out(s=""):
    print(s); lines.append(s)

# ---- run R: relaxation
d = network("relax"); t = d["x"]
v = np.vstack([d[f"v(h_v{i+1})"] for i in range(NV)]).T; h = np.vstack([d[f"v(h_h{m+1})"] for m in range(NH)]).T
ref = rk4(t)
E_sim = np.array([energy(v[k], h[k]) for k in range(len(t))]); E_ref = np.array([energy(ref[k, :NV], ref[k, NV:]) for k in range(len(t))])
Ih = np.array([[d[f"i(Vx_f{m+1}_x{m+1}{i+1})"] for i in range(NV)] for m in range(NH)])   # into hidden line
Iv = np.array([[d[f"i(Vx_g{i+1}_x{m+1}{i+1})"] for i in range(NV)] for m in range(NH)])   # into visible line
out("== run R (relaxation) ==")
out(f"max |state sim - RK4| over 0..1 s: v {np.abs(v - ref[:, :NV]).max():.2e} V, h {np.abs(h - ref[:, NV:]).max():.2e} V")
out(f"final v sim {np.round(v[-1], 5)}  RK4 {np.round(ref[-1, :NV], 5)}")
out(f"final h sim {np.round(h[-1], 5)}  RK4 {np.round(ref[-1, NV:], 5)}")
dE = np.diff(E_sim)
out(f"energy: E(0) = {E_sim[0]:.5f}, E(1 s) = {E_sim[-1]:.5f}, max dE between samples = {dE.max():.2e} (>0 means increase), "
    f"max |E_sim - E_RK4| = {np.abs(E_sim - E_ref).max():.2e}")
out(f"per resistor: max |I_into_hidden + I_into_visible| = {np.abs(Ih + Iv).max():.2e} A, max |I| = {np.abs(Ih).max():.3f} A")
for m in range(NH):
    for i in range(NV):
        out(f"  R_{m+1}{i+1} = {R1/XI[m,i]:.4g} Ohm: max|Ih+Iv| = {np.abs(Ih[m,i]+Iv[m,i]).max():.2e} A, "
            f"range Ih = [{Ih[m,i].min():+.4f}, {Ih[m,i].max():+.4f}] A")
J_h = np.array([d[f"i(VR1_h{m+1})"] for m in range(NH)]); J_v = np.array([d[f"i(VR1_v{i+1})"] for i in range(NV)])
out(f"KCL: max |J_h(R1) - sum_i Ih| = {np.abs(J_h - Ih.sum(1)).max():.2e} A, max |J_v(R1) - sum_mu Iv| = {np.abs(J_v - Iv.sum(0)).max():.2e} A")

# ---- run X: excited, regression of weight matrices from each side
dx = network("excite")
gL = np.vstack([dx[f"v(g{i+1})"] for i in range(NV)]); fL = np.vstack([dx[f"v(f{m+1})"] for m in range(NH)])
Jh = np.vstack([dx[f"i(VR1_h{m+1})"] for m in range(NH)]); Jv = np.vstack([dx[f"i(VR1_v{i+1})"] for i in range(NV)])
Wh = np.zeros((NH, NV)); Wv = np.zeros((NV, NH)); conds = []
for m in range(NH):
    M = (gL - fL[m]).T; Wh[m] = np.linalg.lstsq(M, Jh[m], rcond=None)[0]; conds.append(np.linalg.cond(M))
for i in range(NV):
    M = (fL - gL[i]).T; Wv[i] = np.linalg.lstsq(M, Jv[i], rcond=None)[0]; conds.append(np.linalg.cond(M))
out("\n== run X (excited), weights recovered from the per-neuron R1 currents only ==")
out(f"regressor condition numbers: {np.round(conds, 1)}")
out("W_hidden (from J_mu)       =\n" + np.array2string(Wh, precision=6))
out("W_visible^T (from J_i)     =\n" + np.array2string(Wv.T, precision=6))
out("xi (set)                   =\n" + np.array2string(XI, precision=6))
out(f"max |W_hidden - W_visible^T| = {np.abs(Wh - Wv.T).max():.2e},  max |W_hidden - xi| = {np.abs(Wh - XI).max():.2e} S")
open(f"{OUT}/step7_summary.txt", "w").write("\n".join(lines) + "\n")

fig, ax = plt.subplots(2, 2, figsize=(13, 8))
for i in range(NV):
    ax[0, 0].plot(t, v[:, i], lw=2, label=f"v{i+1} sim"); ax[0, 0].plot(t, ref[:, i], "k--", lw=0.8)
for m in range(NH):
    ax[0, 0].plot(t, h[:, m], lw=2, label=f"h{m+1} sim"); ax[0, 0].plot(t, ref[:, NV + m], "k--", lw=0.8)
ax[0, 0].set_title("run R: states (dashed: Python RK4 of the DenseAM ODE)"); ax[0, 0].set_xlabel("t [s]"); ax[0, 0].set_ylabel("V")
ax[0, 0].legend(fontsize=7, ncol=2)
ax[0, 1].plot(t, E_sim, lw=2, label="E from simulated states"); ax[0, 1].plot(t, E_ref, "k--", lw=0.8, label="E from RK4")
ax[0, 1].set_title("run R: DenseAM energy (monotone decrease)"); ax[0, 1].set_xlabel("t [s]"); ax[0, 1].legend(fontsize=8)
for m in range(NH):
    for i in range(NV):
        l, = ax[1, 0].plot(t, Ih[m, i], lw=2, label=f"R{m+1}{i+1}: into f{m+1}")
        ax[1, 0].plot(t, -Iv[m, i], "--", color="k", lw=0.8)
ax[1, 0].set_title("run R: resistor current into hidden line (solid) and minus current into visible line (dashed)", fontsize=9)
ax[1, 0].set_xlabel("t [s]"); ax[1, 0].set_ylabel("A"); ax[1, 0].legend(fontsize=7, ncol=2)
x = np.arange(NH * NV)
ax[1, 1].bar(x - 0.25, XI.ravel(), 0.25, label="xi set")
ax[1, 1].bar(x, Wh.ravel(), 0.25, label="W from hidden currents")
ax[1, 1].bar(x + 0.25, Wv.T.ravel(), 0.25, label="W^T from visible currents")
ax[1, 1].set_xticks(x); ax[1, 1].set_xticklabels([f"{m+1},{i+1}" for m in range(NH) for i in range(NV)])
ax[1, 1].set_xlabel("(mu, i)"); ax[1, 1].set_ylabel("S"); ax[1, 1].legend(fontsize=8)
ax[1, 1].set_title(f"run X: recovered weights, max |W_h - W_v^T| = {np.abs(Wh - Wv.T).max():.1e} S")
for a_ in ax.ravel(): a_.grid(alpha=.3)
fig.tight_layout(); fig.savefig(f"{FIG}/step7_c6.png", dpi=120)
