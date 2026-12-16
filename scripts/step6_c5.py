"""Step 6: check C5, shared-emitter BJT block -> I_C,mu = I_EE * softmax(h/V_T).

Block (paper Fig. 8): N = 4 npn, common emitter node ve, ideal tail current IEE from ve to the lowest supply,
collector resistor R_C from VCC to each collector, bases driven by ideal voltage sources V_B0 + h_mu.
Ammeter (0 V source) between VCC and each R_C: i(VmC<k>) = I_C,k (plus nothing else: R_C carries only I_C).
Configurations (values chosen here, logged):
  2N5088_paper : model Q2N5088 (sims/models/2N5088.mod), VCC = 5 V, R_C = 40 Ohm, IEE = 25 mA, V_B0 = 0 V (paper App. C)
  2N5088_100u  : same model, VCC = 5 V, R_C = 10 kOhm, IEE = 100 uA, V_B0 = 0 V (same 1 V swing, lower current)
  npn13G2      : IHP SG13G2 npn13G2 Nx=1 (hbt_typ), bn tied to 0 V (lowest supply), VCC = 1.5 V, R_C = 30 kOhm,
                 IEE = 10 uA, V_B0 = 0.9 V (0.3 V swing)
Input: h = [h1, +20 mV, 0, -20 mV], h1 swept -150 .. +150 mV in 1 mV steps (DC sweep of Vb1).
beta_fit: least-squares slope of ln(I_C1/I_C3) vs (h1 - h3) over the full sweep.
"""
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import run, read_wrdata, OUT, FIG, vt, ROOT

HO = [0.02, 0.0, -0.02]          # h2, h3, h4 [V]
SW = 0.15                         # h1 sweep half range [V]
CFG = {
    "2N5088_paper": dict(dev="2N5088", VCC=5.0, RC=40.0, IEE=25e-3, VB0=0.0),
    "2N5088_100u":  dict(dev="2N5088", VCC=5.0, RC=10e3, IEE=100e-6, VB0=0.0),
    "npn13G2":      dict(dev="npn13G2", VCC=1.5, RC=30e3, IEE=10e-6, VB0=0.9),
}


def netlist(dev, VCC, RC, IEE, VB0, T, fixedC=False, selft=1, tag=""):
    s = f"* step6 softmax block {tag}: dev={dev} VCC={VCC} RC={RC} IEE={IEE} VB0={VB0} T={T} fixedC={fixedC} selft={selft}\n"
    if dev == "2N5088":
        s += f".include {ROOT}/sims/models/2N5088.mod\n"
    else:
        s += ".lib cornerHBT.lib hbt_typ\n"
    s += f".temp {T}\nVCC vcc 0 {VCC}\nIEE ve 0 {IEE:g}\n"
    hs = [0.0] + HO
    for k in range(1, 5):
        s += f"Vb{k} b{k} 0 {VB0 + hs[k-1]:.6g}\n"
        if fixedC:   # collector held at fixed voltage VCC - IEE*RC/2 (no I_C-dependent V_CE: removes Early modulation)
            s += f"VmC{k} vcc_f c{k} 0\n"
        else:
            s += f"VmC{k} vcc r{k} 0\nRC{k} r{k} c{k} {RC:g}\n"
        if dev == "2N5088":
            s += f"Q{k} c{k} b{k} ve Q2N5088\n"
        else:
            s += f"XQ{k} c{k} b{k} ve 0 npn13G2 Nx=1 selft={selft}\n"
    if fixedC:
        s += f"VCCF vcc_f 0 {VCC - IEE * RC / 2:.6g}\n"
    return s


def sim(name, T, fixedC=False, selft=1, IEE=None, RC=None, cfg=None):
    c = dict(CFG[cfg or name]);
    if IEE is not None: c["IEE"] = IEE
    if RC is not None: c["RC"] = RC
    tag = f"{name}_T{T:+.0f}" + ("_fixC" if fixedC else "") + ("_noSH" if selft == 0 else "")
    fn = f"{OUT}/step6_{tag}.txt"
    vecs = [f"i(VmC{k})" for k in range(1, 5)] + [f"i(Vb{k})" for k in range(1, 5)] + ["v(ve)"] + [f"v(c{k})" for k in range(1, 5)]
    s = netlist(c["dev"], c["VCC"], c["RC"], c["IEE"], c["VB0"], T, fixedC, selft, tag)
    s += (f".control\ndc Vb1 {c['VB0']-SW:.6g} {c['VB0']+SW:.6g} 1m\nwrdata {fn} {' '.join(vecs)}\n.endc\n.end\n")
    run("step6", f"step6_{tag}", s, log=False)
    d = read_wrdata(fn, vecs)
    h1 = d["x"] - c["VB0"]
    IC = np.vstack([d[f"i(VmC{k})"] for k in range(1, 5)])          # A, >0
    IB = -np.vstack([d[f"i(Vb{k})"] for k in range(1, 5)])          # current into the base
    H = np.vstack([h1] + [np.full_like(h1, x) for x in HO])
    VT = vt(T)
    sm = np.exp(H / VT); sm /= sm.sum(0)
    y = np.log(IC[0] / IC[2]); x = h1 - HO[1]
    beta_fit = np.polyfit(x, y, 1)[0]
    local = np.gradient(y, x)
    smf = np.exp(H * beta_fit); smf /= smf.sum(0)
    r = dict(cfg=c, T=T, h1=h1, IC=IC, IB=IB, VE=d["v(ve)"], VC=np.vstack([d[f"v(c{k})"] for k in range(1, 5)]),
             VT=VT, beta_fit=beta_fit, local=local,
             err_ideal=np.abs(IC / c["IEE"] - sm).max(),                 # vs I_EE*softmax(h/V_T)
             err_fitbeta=np.abs(IC / IC.sum(0) - smf).max(),             # shape only, with fitted beta, normalized
             alpha=(IC.sum(0) / c["IEE"]),                               # sum I_C / I_EE
             tag=tag)
    return r


if __name__ == "__main__":
    lines = []
    def out(s=""):
        print(s); lines.append(s)
    R = {}
    out("== C5: softmax block, h = [h1, +20m, 0, -20m], h1 = -150..+150 mV ==")
    out("config          T[C]   VT[mV]  1/VT[1/V]  beta_fit[1/V]  beta_fit*VT  max|IC/IEE-softmax(h/VT)|  max|IC/sumIC-softmax(beta_fit h)|  sumIC/IEE min..max")
    for name in CFG:
        for T in (-20, 27, 85):
            r = sim(name, T); R[(name, T)] = r
            out(f"{name:14s} {T:5d}  {r['VT']*1e3:6.3f}  {1/r['VT']:8.3f}   {r['beta_fit']:9.3f}     {r['beta_fit']*r['VT']:.4f}       "
                f"{r['err_ideal']:.3e}                {r['err_fitbeta']:.3e}                    {r['alpha'].min():.5f}..{r['alpha'].max():.5f}")
    # attribution runs at 27 degC
    out("\n== attribution at 27 degC ==")
    out("run                         beta_fit*VT  max|IC/IEE-softmax(h/VT)|  max|IC/sumIC-softmax(h/VT)|")
    att = {}
    for name in CFG:
        for fixedC in (False, True):
            r = sim(name, 27, fixedC=fixedC); att[(name, fixedC, 1)] = r
            VT = r["VT"]; H = np.vstack([r["h1"]] + [np.full_like(r["h1"], x) for x in HO]); sm = np.exp(H / VT); sm /= sm.sum(0)
            out(f"{r['tag']:27s} {r['beta_fit']*VT:.4f}       {r['err_ideal']:.3e}                {np.abs(r['IC']/r['IC'].sum(0)-sm).max():.3e}")
    r = sim("npn13G2", 27, selft=0); att[("npn13G2", False, 0)] = r
    VT = r["VT"]; H = np.vstack([r["h1"]] + [np.full_like(r["h1"], x) for x in HO]); sm = np.exp(H / VT); sm /= sm.sum(0)
    out(f"{r['tag']:27s} {r['beta_fit']*VT:.4f}       {r['err_ideal']:.3e}                {np.abs(r['IC']/r['IC'].sum(0)-sm).max():.3e}")
    # I_EE sweep at 27 degC, swing I_EE*R_C kept constant
    out("\n== tail-current sweep at 27 degC (I_EE*R_C constant: 1 V for 2N5088, 0.3 V for npn13G2) ==")
    out("device    IEE[A]     RC[Ohm]    beta_fit*VT  max|IC/IEE-softmax(h/VT)|  max|IC/sumIC-softmax(beta_fit h)|  min sumIC/IEE")
    sweep = {}
    for dev, cfg, swing, Is in [("2N5088", "2N5088_100u", 1.0, np.logspace(-7, np.log10(5e-2), 14)),
                                ("npn13G2", "npn13G2", 0.3, np.logspace(-8, np.log10(5e-3), 14))]:
        for I in Is:
            r = sim(f"{dev}_I{I:.2e}", 27, IEE=I, RC=swing / I, cfg=cfg)
            sweep.setdefault(dev, []).append((I, r["beta_fit"] * r["VT"], r["err_ideal"], r["err_fitbeta"], r["alpha"].min()))
            out(f"{dev:8s} {I:9.3e}  {swing/I:9.3e}   {r['beta_fit']*r['VT']:.4f}       {r['err_ideal']:.3e}                "
                f"{r['err_fitbeta']:.3e}                    {r['alpha'].min():.5f}")
    open(f"{OUT}/step6_summary.txt", "w").write("\n".join(lines) + "\n")
    np.save(f"{OUT}/step6_sweep.npy", np.array([sweep["2N5088"], sweep["npn13G2"]], dtype=object), allow_pickle=True)

    # ---- plots
    fig, ax = plt.subplots(2, 3, figsize=(15, 8))
    cols = {-20: "tab:blue", 27: "tab:green", 85: "tab:red"}
    for j, name in enumerate(CFG):
        for T in (-20, 27, 85):
            r = R[(name, T)]; VT = r["VT"]
            H = np.vstack([r["h1"]] + [np.full_like(r["h1"], x) for x in HO]); sm = np.exp(H / VT); sm /= sm.sum(0)
            ax[0, j].plot(r["h1"] * 1e3, r["IC"][0] / r["cfg"]["IEE"], color=cols[T], lw=2, label=f"Q1 sim {T} C")
            ax[0, j].plot(r["h1"] * 1e3, sm[0], "k--", lw=0.8)
            ax[0, j].plot(r["h1"] * 1e3, r["IC"][2] / r["cfg"]["IEE"], color=cols[T], lw=1, alpha=0.6)
            ax[1, j].plot(r["h1"][3:-3] * 1e3, r["local"][3:-3] * VT, color=cols[T], label=f"{T} C")  # end points: np.gradient artifact
        c = R[(name, 27)]["cfg"]
        ax[0, j].set_title(f"{name}: IEE={c['IEE']:g} A, RC={c['RC']:g} Ohm, VCC={c['VCC']:g} V", fontsize=9)
        ax[0, j].set_xlabel("h1 [mV]"); ax[0, j].set_ylabel("I_C / I_EE (Q1 thick, Q3 thin); dashed: softmax(h/V_T)")
        ax[0, j].legend(fontsize=7); ax[0, j].grid(alpha=.3)
        ax[1, j].set_xlabel("h1 [mV]"); ax[1, j].set_ylabel("local slope d ln(I_C1/I_C3)/dh1  x V_T   (ideal = 1)")
        ax[1, j].legend(fontsize=7); ax[1, j].grid(alpha=.3)
    fig.tight_layout(); fig.savefig(f"{FIG}/step6_c5_softmax.png", dpi=120)

    fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
    for dev, mk in [("2N5088", "o-"), ("npn13G2", "s-")]:
        a = np.array(sweep[dev], dtype=float)
        ax[0].semilogx(a[:, 0], a[:, 1], mk, label=dev)
        ax[1].loglog(a[:, 0], a[:, 2], mk, label=dev)
        ax[2].semilogx(a[:, 0], 1 - a[:, 4], mk, label=dev)
    ax[0].axvline(25e-3, color="tab:blue", ls=":", lw=1); ax[0].axvline(10e-6, color="tab:orange", ls=":", lw=1)
    ax[0].set_ylabel("beta_fit * V_T"); ax[0].set_title("fitted softmax gain / (1/V_T), 27 C")
    ax[1].set_ylabel("max |I_C/I_EE - softmax(h/V_T)|"); ax[1].set_title("absolute error of normalized currents")
    ax[2].set_ylabel("1 - min(sum I_C / I_EE)"); ax[2].set_title("current lost to base (1 - alpha)")
    ax[2].set_yscale("log")
    for a_ in ax: a_.set_xlabel("I_EE [A]"); a_.grid(alpha=.3, which="both"); a_.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(f"{FIG}/step6_c5_iee_sweep.png", dpi=120)
