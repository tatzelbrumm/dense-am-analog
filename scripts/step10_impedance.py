"""Step 10: impedance-window study of one hidden neuron (Fig. 7) built with SG13G2 PDK resistors and the step 9 CMOS op-amp.

Owner's choices (2026-12-16): accuracy targets 0.1 %, 1 %, 5 %; PDK passives rsil / rppd / rhigh for R1..R10 AND the
crossbar; C_line 50 / 200 / 500 fF per crossbar line; Monte Carlo 100 runs; transient noise where possible.
Fixed values (sims/../sudelbuecher notes, proposal): R1 = R0, crossbar R = R0/xi' with xi' = [0.4, 0.4, 0.2] (S = 1),
R2..R8 = R10 = 2 R0, R9 = S R10 = 2 R0; tau = R2 C1 = 10 tau_GBW; op-amp = scripts/cmos_opamp.py (205 uA, tt);
stimulus = step 9 (g: 0 -> [0.15, 0.075, 0.2] V, b = 0.05 V, target h = 0.18 V rel. V_REF, step = 0.13 V); 27 degC.

Stages (python3 step10_impedance.py <stage>):
  size     geometry of every resistor value per device and target; L corrected twice from simulated r_dc
  opload   op-amp DC gain vs resistive load (sizes the lower end of the window)
  nominal  transient per (device, target, R0, C_line), mos_tt / res_typ, CMOS op-amps, plus .op with ideal op-amps
  mc       100-seed .op Monte Carlo per (device, target, R0): res_typ_mismatch + mos_tt_mismatch, mm_ok=1 on every device;
           once with CMOS op-amps, once with ideal op-amps (resistor-only part)
  noise    .noise at the fixed point (all PDK device noise: resistor thermal + flicker, PSP MOS noise)
  trnoise  transient noise cross-check (subset): explicit trnoise sources, see trnoise()
  plot     figures + summary
"""
import os, re, sys, subprocess, shutil, numpy as np
from multiprocessing import Pool
from common import OUT, FIG, ROOT, SPICEINIT, K_B
from neuron import neuron, xres, OPAMP_IDEAL
from cmos_opamp import opamp_cmos, VDDO, VSSO

SIM = os.path.join(ROOT, "sims", "step10")
DEVS = ["rsil", "rppd", "rhigh"]
RSH = {"rsil": 7.0, "rppd": 260.0, "rhigh": 1360.0}            # Ohm/sq, cornerRES.lib res_typ
A_MM = {"rsil": 1.7, "rppd": 2.0, "rhigh": 5.0}                 # %um, local rsh mismatch (cornerRES.lib *_mm);
#   step 10 probe fit over 6 geometries x 300 seeds: sigma(dR/R) = A/sqrt(W L) with A = 1.67 / 1.99 / 5.22 %um, w and l terms
#   negligible -> sizing uses this law with the library values.
WMIN = 0.5                                                      # um, ASSUMPTION: minimum drawn width (subckt default w)
R0S = [1e3, 3e3, 10e3, 30e3, 100e3, 300e3, 1e6]
TARGETS = [0.001, 0.01, 0.05]
CLS = [50e-15, 200e-15, 200e-15 * 2.5]
NSIG_RULE = 9                                                   # per-resistor sigma = target / 9 (ASSUMPTION, checked by MC)
XI = np.array([0.4, 0.4, 0.2]); S = XI.sum()
G1 = 0.25 * np.array([0.6, 0.3, 0.8]); B = 0.05; TARGET = (XI * G1).sum() + B; STEP = TARGET - B
TEMP_K = 300.15
NMC = 100
CF = 0.0                                                        # feedback capacitor across R1, R9, R8 (stage suffix _cf)
SUF = ""                                                        # "" or "_cf": output directory / file suffix
CA, CP, LHEAD = 0.09e-15, 0.05e-15, 0.86                        # F/um^2 body (measured 96.3 fF for 10x100 um), F/um, um


def opamp_params():
    s = open(f"{OUT}/step9_opamp_summary.txt").read()
    return float(re.search(r"A0 = ([\d.]+)", s).group(1)), float(re.search(r"\(GBW\) = ([\d.]+) MHz", s).group(1)) * 1e6


A0, GBW = opamp_params(); TG = 1 / (2 * np.pi * GBW); TAU = 10 * TG


def values(R0):
    """name -> resistance for one neuron + its 3 crossbar resistors."""
    v = {"R1": R0}
    for n in range(2, 11):
        v[f"R{n}"] = 2 * R0
    for i in range(3):
        v[f"Rx{i+1}"] = R0 / XI[i]
    return v


def run(sub, name, net, timeout=900):
    d = os.path.join(SIM, sub); os.makedirs(d, exist_ok=True)
    if not os.path.exists(os.path.join(d, ".spiceinit")):
        shutil.copy(SPICEINIT, os.path.join(d, ".spiceinit"))
    open(os.path.join(d, name + ".cir"), "w").write(net)
    p = subprocess.run(["ngspice", "-b", name + ".cir"], cwd=d, capture_output=True, text=True, timeout=timeout)
    t = p.stdout + p.stderr
    if p.returncode or any(l.lower().startswith("error") for l in t.splitlines()):
        raise RuntimeError(f"{d}/{name}.cir\n{t[-2000:]}")
    return t


# ---------------------------------------------------------------- sizing
def geom0(dev, T, R):
    """Minimum-area geometry: sqrt(W L) = A/sigma_u, sigma_u = T/NSIG_RULE; L/W = R/Rsh; W >= WMIN (then L from R)."""
    su = T * 100 / NSIG_RULE                                    # %
    area = (A_MM[dev] / su) ** 2                                # um^2
    W = np.sqrt(area * RSH[dev] / R)
    if W < WMIN:
        W = WMIN
    return W, R / RSH[dev] * W


def size():
    rows = []
    for dev in DEVS:
        for T in TARGETS:
            Rs = sorted({r for R0 in R0S for r in values(R0).values()})
            g = {R: list(geom0(dev, T, R)) for R in Rs}
            for it in range(3):
                net = [f"step10 size {dev} T={T}", ".lib cornerRES.lib res_typ", "V1 a 0 0.01"]
                net += [f"XR{j} a 0 0 {dev} w={g[R][0]:.6g}u l={g[R][1]:.6g}u" for j, R in enumerate(Rs)]
                net += [".control", "op"] + [f"echo RDC {j} $&@n.xr{j}.nr1[r_dc]" for j in range(len(Rs))] + [".endc", ".end"]
                o = run("size", f"size_{dev}_{T:g}", "\n".join(net) + "\n")
                rdc = {int(l.split()[1]): float(l.split()[2]) for l in o.splitlines() if l.startswith("RDC")}
                if it < 2:
                    for j, R in enumerate(Rs):
                        g[R][1] *= R / rdc[j]
            for j, R in enumerate(Rs):
                W, L = g[R]
                rows.append((dev, T, R, W, L, rdc[j], W * L, CA * (L + LHEAD) * W + CP * (L + LHEAD + W),
                             A_MM[dev] / np.sqrt(W * L)))
    with open(f"{OUT}/step10_geometry.txt", "w") as f:
        f.write("# device target R_target[Ohm] W[um] L[um] R_dc_sim[Ohm] area_WL[um2] C_body_total[F] sigma_R/R[%]\n")
        for r in rows:
            f.write(f"{r[0]} {r[1]:g} {r[2]:.6g} {r[3]:.5g} {r[4]:.6g} {r[5]:.6g} {r[6]:.6g} {r[7]:.4g} {r[8]:.4g}\n")
    print(f"{len(rows)} geometries -> {OUT}/step10_geometry.txt")


def geometry():
    g = {}
    for l in open(f"{OUT}/step10_geometry.txt"):
        if l.startswith("#"):
            continue
        p = l.split(); g[(p[0], float(p[1]), float(p[2]))] = (float(p[3]), float(p[4]), float(p[6]), float(p[7]))
    return g


def rkey(R):
    return float(f"{R:.6g}")


# ---------------------------------------------------------------- netlist
def build(dev, T, R0, CL, opamp="cmos", mm=False, stim="step", t0=0.0, extra="", pdk=True):
    """One neuron + crossbar, every R replaced by a PDK resistor (bn -> vsso, the substrate). C1 ideal (ASSUMPTION)."""
    G = geometry(); v = values(R0)
    net = f"* step10 {dev} T={T:g} R0={R0:g} CL={CL:g} opamp={opamp} mm={mm}\n"
    net += f".lib cornerMOSlv.lib {'mos_tt_mismatch' if mm else 'mos_tt'}\n"
    net += f".lib cornerRES.lib {'res_typ_mismatch' if mm else 'res_typ'}\n"
    net += f"VDDO vddo 0 {VDDO}\nVSSO vsso 0 {VSSO}\n"
    if opamp == "cmos":
        oa = opamp_cmos()
        if mm:
            oa = re.sub(r"(sg13_lv_[np]mos [^\n]*)", r"\1 mm_ok=1", oa)
        net += oa; op = "opamp_cmos"
    else:
        net += OPAMP_IDEAL; op = "opamp_ideal"
    for i in range(3):
        if stim == "step":
            net += f"Vg{i+1} g{i+1} 0 PWL(0 0 {t0:.6g} 0 {t0 + 0.2e-9:.6g} {G1[i]:g})\n"
        else:
            net += f"Vg{i+1} g{i+1} 0 DC {G1[i]:g} AC {1 if i == 0 else 0}\n"
        net += xres("f1", f"g{i+1}", v[f"Rx{i+1}"], f"h1_{i+1}")
    net += neuron("h1", "f1", S, B, R1=v["R1"], Rn=2 * R0, C1=TAU / (2 * R0), f="lin", opamp=op)
    net += f"Cline f1 0 {CL:g}\n"
    if CF > 0:                                                   # lead capacitors: U1 (f1-m), U2 (s-u2m), U3 (d-u3m)
        net += f"CF1 f1 m_h1 {CF:g}\nCF9 s_h1 u2m_h1 {CF:g}\nCF8 d_h1 u3m_h1 {CF:g}\n"
    mmok = " mm_ok=1" if mm else ""

    def sub(m):
        name, a, b, val = m.group(1), m.group(2), m.group(3), float(m.group(4))
        W, L, _, _ = G[(dev, T, rkey(val))]
        return f"X{name} {a} {b} vsso {dev} w={W:.6g}u l={L:.6g}u{mmok}"
    if pdk:
        net = re.sub(r"^(R\d+_h1|Rx_h1_\d) (\S+) (\S+) ([0-9.eE+-]+)$", sub, net, flags=re.M)
    return net + extra


def settle(t, h, x):
    he = h[-1]; bad = np.nonzero(np.abs(h - he) > x * STEP)[0]
    return np.nan if len(bad) == 0 else t[min(bad[-1] + 1, len(t) - 1)]


def nominal_one(a):
    """Transient with CMOS op-amps. The decimated waveform (<= 1500 points) is the stored result; all metrics are computed
    from it, so a rerun reuses it (delete the .txt to force a new simulation). A run longer than 600 s is 'timeout'."""
    dev, T, R0, CL = a
    tag = f"nom_{dev}_{T:g}_{R0:g}_{CL*1e15:g}f"
    fn = os.path.join(SIM, f"nom{SUF}", tag + ".txt")
    state = None
    if not (os.path.exists(fn) and "decimated" in open(fn).readline()):
        t_end = 80 * TAU
        for ext in range(3):                                     # t_end up to 100 x the base window
            t0 = 0.05 * t_end
            net = build(dev, T, R0, CL, t0=t0, extra=(
                f".options reltol=1e-5\n.control\ntran {t_end/20000:.4g} {t_end:.6g} 0 {t_end/20000:.4g}\n"
                f"linearize v(h_h1) v(f1)\nwrdata {fn} v(h_h1) v(f1)\n.endc\n.end\n"))
            try:
                run(f"nom{SUF}", tag, net, timeout=600)
            except subprocess.TimeoutExpired:
                state = "timeout"; break                         # keeps the previous window's waveform
            a_ = np.loadtxt(fn); t = a_[:, 0] - t0; h = a_[:, 1]
            tail = h[t > 0.9 * (t_end - t0)]
            if np.ptp(tail) < 0.1 * min(TARGETS) * STEP or abs(tail[-1] - tail[0]) < 0.9 * np.ptp(tail):
                break
            t_end *= 10
        a_ = np.loadtxt(fn)                                      # wrdata time starts at 0; t0 = 0.05 t_end
        t = a_[:, 0] - 0.05 * a_[-1, 0]; k = max(1, len(t) // 1500)
        np.savetxt(fn, np.c_[t[::k], a_[::k, 1], a_[::k, 3]], fmt="%.6e",
                   header=f"t-t0[s] v(h_h1)[V] v(f1)[V]  (decimated){'  TIMEOUT' if state == 'timeout' else ''}")
    hdr = open(fn).readline(); d = np.loadtxt(fn); t, h, f = d[:, 0], d[:, 1], d[:, 2]
    tail = h[t > 0.9 * t[-1]]
    if "TIMEOUT" in hdr:
        state = "timeout"
    elif np.ptp(tail) < 0.1 * min(TARGETS) * STEP:              # settled to 1e-4 of the step over the last 10 %
        state = "settled"
    elif abs(tail[-1] - tail[0]) < 0.9 * np.ptp(tail):          # not monotone over the last 10 % -> ringing/oscillation
        state = "oscillating"
    else:
        state = "slow"
    m = t > 0
    res = dict(state=state, dev=dev, T=T, R0=R0, CL=CL, t_end=t[-1], hend=h[-1], err=(h[-1] - TARGET) / STEP,
               over=(h[m].max() - h[-1]) / STEP, ts5=settle(t[m], h[m], 0.05), ts1=settle(t[m], h[m], 0.01),
               ts01=settle(t[m], h[m], 0.001), pptail=np.ptp(tail) / STEP, fmax=np.abs(f).max())
    # ideal op-amps, same resistors: resistor-only systematic error
    o = run(f"nom{SUF}", tag + "_ideal", build(dev, T, R0, CL, opamp="ideal", stim="dc",
                                         extra=".control\nset numdgt=10\nop\nprint v(h_h1)\n.endc\n.end\n"))
    res["err_ideal"] = (float(re.search(r"v\(h_h1\) = (\S+)", o).group(1)) - TARGET) / STEP
    return res


def mc_one(a):
    dev, T, R0, opamp, seed = a
    tag = f"mc_{dev}_{T:g}_{R0:g}_{opamp}"
    net = build(dev, T, R0, 200e-15, opamp=opamp, mm=True, stim="dc",
                extra=f".options seed={seed}\n.control\nset numdgt=10\nop\nprint v(h_h1)\n.endc\n.end\n")
    o = run("mc", f"{tag}_s{seed}", net)
    os.remove(os.path.join(SIM, "mc", f"{tag}_s{seed}.cir")) if seed > 1 else None   # keep seed 1 netlist as example
    return (dev, T, R0, opamp, seed, (float(re.search(r"v\(h_h1\) = (\S+)", o).group(1)) - TARGET) / STEP)


def noise_one(a):
    dev, T, R0 = a
    tag = f"noise_{dev}_{T:g}_{R0:g}"
    fn = os.path.join(SIM, f"noise{SUF}", tag + ".txt")
    net = build(dev, T, R0, 200e-15, stim="dc", extra=(
        f".control\nnoise v(h_h1) Vg1 dec 20 1k 10G\nsetplot noise1\nwrdata {fn} onoise_spectrum\n"
        f"setplot noise2\necho NTOT $&onoise_total\n.endc\n.end\n"))
    o = run(f"noise{SUF}", tag, net)
    return (dev, T, R0, float(re.search(r"NTOT (\S+)", o).group(1)))


def trnoise_one(a):
    """Transient-noise cross-check. ngspice simulates device noise only in .noise (small signal); in .tran only independent
    sources with trnoise() are noisy. Circuit: the step 10 neuron with IDEAL resistors (values of R0) and ideal op-amps,
    C_line 200 fF (dev and T only name the case; no PDK resistors: with them, one run took > 7 min). Every resistor R gets a
    series source with white one-sided density 4kTR at 300.15 K: NA = sqrt(4kTR/(2 NT)), NT = tau_GBW/5 (calibrated,
    sims/step10probe/tn.cir). sigma(h) from the transient (t > 50 tau, 400 tau window) is compared with .noise of the same
    circuit (ideal R: thermal noise only) integrated from 1 kHz to 1/(2 NT)."""
    dev, T, R0 = a
    tag = f"trn_ideal_R_{R0:g}"
    NT = TG / 5; t_end = 400 * TAU
    net = build(dev, T, R0, 200e-15, opamp="ideal", stim="dc", pdk=False)
    out = []
    for l in net.splitlines():
        m = re.match(r"^(R\d+_h1|Rx_h1_\d) (\S+) (\S+) ([0-9.eE+-]+)$", l)
        if m:
            na = np.sqrt(4 * K_B * TEMP_K * float(m.group(4)) / (2 * NT))
            out.append(f"{m.group(1)} {m.group(2)} n_{m.group(1)} {m.group(4)}")
            out.append(f"Vn_{m.group(1)} n_{m.group(1)} {m.group(3)} dc 0 trnoise({na:.5g} {NT:.5g} 0 0)")
        else:
            out.append(l)
    out = "\n".join(out) + (f"\n.control\ntran {NT:.4g} {t_end:.5g} 0 {NT:.4g}\n"
                            f"linearize v(h_h1)\nlet x = v(h_h1)[{int(50*TAU/NT)},length(v(h_h1))-1]\n"
                            f"let m = mean(x)\nlet sd = sqrt(mean((x-m)*(x-m)))\necho TRN $&sd\n.endc\n.end\n")
    o = run("trnoise", tag, out)
    sd = float(re.search(r"TRN (\S+)", o).group(1))
    o2 = run("trnoise", tag + "_ac", build(dev, T, R0, 200e-15, opamp="ideal", stim="dc", pdk=False, extra=(
        f".control\nnoise v(h_h1) Vg1 dec 20 1k {1/(2*NT):.4g}\nsetplot noise2\necho NTOT $&onoise_total\n.endc\n.end\n")))
    return (dev, T, R0, sd, float(re.search(r"NTOT (\S+)", o2).group(1)))


def opload():
    """Open-loop DC transfer of the CMOS op-amp with a resistive load R_L from out to V_REF (node 0): inm = 0,
    DC sweep of inp from -20 mV to +20 mV in 10 uV steps. A_ol = d v(out)/d v(inp) at v(out) = 0 and at v(out) = +0.18 V
    (np.gradient on the sweep); output swing = max / min of v(out) over the sweep."""
    rows = []
    for RL in [300, 1e3, 3e3, 1e4, 3e4, 1e5, 1e6, 1e9]:
        fn = os.path.join(SIM, "opload", f"opload_{RL:g}.txt")
        net = (f"opload RL={RL:g}\n.lib cornerMOSlv.lib mos_tt\nVDDO vddo 0 {VDDO}\nVSSO vsso 0 {VSSO}\n" + opamp_cmos() +
               f"Vin inp 0 0\nVm inm 0 0\nXU inm inp out opamp_cmos\nRL out 0 {RL:g}\n"
               f".control\ndc Vin -0.02 0.02 10u\nwrdata {fn} v(out)\n.endc\n.end\n")
        run("opload", f"opload_{RL:g}", net)
        d = np.loadtxt(fn); x, y = d[:, 0], d[:, 1]; g = np.gradient(y, x)
        a0 = g[np.argmin(np.abs(y))] if y.min() < 0 < y.max() else np.nan
        a18 = g[np.argmin(np.abs(y - 0.18))] if y.min() < 0.18 < y.max() else np.nan
        rows.append((RL, a0, a18, y.max(), y.min()))
    with open(f"{OUT}/step10_opload.txt", "w") as f:
        f.write("# R_L[Ohm] A_ol at v(out)=0  A_ol at v(out)=+0.18 V  v(out)max[V]  v(out)min[V]  (rel. V_REF; nan = level not reached)\n")
        for r in rows:
            f.write(f"{r[0]:g} {r[1]:.4g} {r[2]:.4g} {r[3]:+.4f} {r[4]:+.4f}\n")
    print(open(f"{OUT}/step10_opload.txt").read())


def plot():
    """Figures and the window summary. Pass criteria (each stated, applied per device, target T, R0):
      dyn   : 'settled' (not oscillating, not still drifting) at all three C_line
      acc_r : resistor-only static error, ideal op-amps, MC: |mean| + 3 sigma <= T
      acc_c : full static error, CMOS op-amps with MOS + resistor mismatch, MC: |mean| + 3 sigma <= T
      noise : 3 sigma of v(h) noise (.noise, 1 kHz..10 GHz) <= T x 0.13 V
    window = R0 values passing dyn, acc_r and noise (resistors judged with ideal op-amps); acc_c reported separately."""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    nom = {}
    for l in open(f"{OUT}/step10_nominal{SUF}.txt"):
        if l[0] == "#": continue
        p = l.split(); nom[(p[1], float(p[2]), float(p[3]), float(p[4]))] = dict(
            state=p[0], err=float(p[7]), erri=float(p[8]), over=float(p[9]), ts={0.05: float(p[10]), 0.01: float(p[11]), 0.001: float(p[12])})
    mc = {}
    for l in open(f"{OUT}/step10_mc.txt"):
        if l[0] == "#": continue
        p = l.split(); mc.setdefault((p[0], float(p[1]), float(p[2]), p[3]), []).append(float(p[5]))
    mcs = {k: (np.mean(v), np.std(v, ddof=1), len(v)) for k, v in mc.items()}
    noi = {}
    for l in open(f"{OUT}/step10_noise{SUF}.txt"):
        if l[0] == "#": continue
        p = l.split(); noi[(p[0], float(p[1]), float(p[2]))] = float(p[3])
    G = geometry()
    def area(dev, T, R0):
        v = values(R0); n = sum(G[(dev, T, rkey(v[k]))][2] for k in v if not k.startswith("Rx"))
        x = sum(G[(dev, T, rkey(v[k]))][2] for k in v if k.startswith("Rx")) / 3
        cb = max(G[(dev, T, rkey(v[k]))][3] for k in v)
        return n, x, cb
    R = np.array(R0S)
    lines = [f"# step 10 summary{SUF}{(' (CF = %g F across R1, R9, R8)' % CF) if CF else ''}. err = (h* - 0.18 V)/0.13 V. MC: 100 seeds. noise: .noise 1 kHz..10 GHz, C_line 200 fF.",
             "# dev  T  R0  state(50/200/500 fF)  ts@T[ns](200 fF)  nom_err_cmos  nom_err_ideal  MCcmos mean/sigma  MCideal mean/sigma  "
             "noise_rms[uV]  area_neuron[um2]  area_xbar_avg[um2]  C_body_max[fF]  pass(dyn,acc_r,noise,acc_c)"]
    win = {}
    for dev in DEVS:
        for T in TARGETS:
            for R0 in R0S:
                st = [nom[(dev, T, R0, cl)]["state"] for cl in CLS]
                mcc, mci = mcs[(dev, T, R0, "cmos")], mcs[(dev, T, R0, "ideal")]
                nz = noi[(dev, T, R0)]; an, ax, cb = area(dev, T, R0)
                ok = (all(x == "settled" for x in st), abs(mci[0]) + 3 * mci[1] <= T, 3 * nz <= T * STEP, abs(mcc[0]) + 3 * mcc[1] <= T)
                if ok[0] and ok[1] and ok[2]: win.setdefault((dev, T), []).append(R0)
                n2 = nom[(dev, T, R0, 200e-15)]
                lines.append(f"{dev:5s} {T:<5g} {R0:<7g} {'/'.join(x[:4] for x in st):14s} {n2['ts'][T]*1e9:9.1f} {n2['err']:+.4%} {n2['erri']:+.5%} "
                             f"{mcc[0]:+.3%}/{mcc[1]:.3%} {mci[0]:+.4%}/{mci[1]:.4%} {nz*1e6:8.1f} {an:10.4g} {ax:10.4g} {cb*1e15:9.4g} "
                             f"{''.join('P' if o else '-' for o in ok)}")
    lines.append("")
    lines.append("# resistor impedance window (dyn + acc_r + noise pass), per device and target:")
    for dev in DEVS:
        for T in TARGETS:
            w = win.get((dev, T), [])
            lines.append(f"{dev:5s} {T:<5g} " + (f"R0 = {min(w):g} .. {max(w):g} Ohm ({len(w)} of {len(R0S)} values)" if w else "empty"))
    open(f"{OUT}/step10_summary{SUF}.txt", "w").write("\n".join(lines) + "\n"); print("\n".join(lines))

    col = {"rsil": "tab:blue", "rppd": "tab:orange", "rhigh": "tab:green"}
    fig, ax = plt.subplots(1, 3, figsize=(16, 5.6), sharey=True)
    for j, T in enumerate(TARGETS):
        a = ax[j]
        for dev in DEVS:
            a.plot(R, [abs(mcs[(dev, T, r, "ideal")][0]) + 3 * mcs[(dev, T, r, "ideal")][1] for r in R0S], "o-", c=col[dev], label=f"{dev}: resistors only, |mean|+3sigma")
            a.plot(R, [abs(mcs[(dev, T, r, "cmos")][0]) + 3 * mcs[(dev, T, r, "cmos")][1] for r in R0S], "s--", c=col[dev], label=f"{dev}: with CMOS op-amps, |mean|+3sigma")
            a.plot(R, [3 * noi[(dev, T, r)] / STEP for r in R0S], "^:", c=col[dev], label=f"{dev}: 3 x noise rms / step")
        a.axhline(T, c="k", lw=1.2); a.set_xscale("log"); a.set_yscale("log"); a.grid(alpha=.3, which="both")
        a.set_title(f"sized for target {T:.1%} (black line)"); a.set_xlabel("R0 [Ohm]  (R1 = R0, R2..R10 = 2 R0)")
    ax[0].set_ylabel("fixed-point error / step (0.13 V)")
    h_, l_ = ax[0].get_legend_handles_labels(); fig.legend(h_, l_, loc="lower center", ncol=3, fontsize=8)
    fig.suptitle("Step 10: static accuracy (MC, 100 seeds) and noise vs impedance level, SG13G2 PDK resistors")
    fig.tight_layout(rect=(0, 0.17, 1, 1))
    fig.savefig(f"{FIG}/step10_accuracy{SUF}.png", dpi=120); plt.close(fig)

    fig, ax = plt.subplots(1, 3, figsize=(16, 4.6), sharey=True)
    mk = {CLS[0]: "o", CLS[1]: "s", CLS[2]: "^"}
    for j, T in enumerate(TARGETS):
        a = ax[j]
        for dev in DEVS:
            for cl in CLS:
                y = np.array([nom[(dev, T, r, cl)]["ts"][T] for r in R0S]); stt = [nom[(dev, T, r, cl)]["state"] for r in R0S]
                good = np.array([x == "settled" for x in stt])
                a.plot(R[good], y[good] * 1e9, mk[cl] + "-", c=col[dev], ms=4, lw=0.8, label=f"{dev}, C_line {cl*1e15:g} fF")
                if (~good).any():
                    a.plot(R[~good], np.full((~good).sum(), 3e5), "x", c=col[dev], ms=9, mew=2)
        a.axhline(TAU * 1e9, c="gray", lw=0.8); a.text(1.1e3, TAU * 1e9 * 1.1, "tau = 10 tau_GBW", fontsize=7)
        a.set_xscale("log"); a.set_yscale("log"); a.grid(alpha=.3, which="both")
        a.set_title(f"settling time to {T:.1%} of the step (x = oscillating / not settled)"); a.set_xlabel("R0 [Ohm]")
    ax[0].set_ylabel("t_s [ns]"); ax[2].legend(fontsize=6, ncol=1); fig.tight_layout()
    fig.savefig(f"{FIG}/step10_settling{SUF}.png", dpi=120); plt.close(fig)

    if SUF:
        return
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.6))
    for dev in DEVS:
        for T, ls in zip(TARGETS, ["-", "--", ":"]):
            ar = np.array([area(dev, T, r) for r in R0S])
            ax[0].plot(R, ar[:, 0], ls, c=col[dev], marker="o", ms=3, label=f"{dev}, {T:.1%}")
            ax[1].plot(R, ar[:, 2] * 1e15, ls, c=col[dev], marker="o", ms=3)
    for a in ax: a.set_xscale("log"); a.set_yscale("log"); a.grid(alpha=.3, which="both"); a.set_xlabel("R0 [Ohm]")
    ax[0].set_ylabel("resistor area W x L, R1..R10 of one neuron [um^2]"); ax[1].set_ylabel("largest body capacitance of one resistor [fF]")
    ax[1].axhline(1, c="gray", lw=0.6); ax[0].legend(fontsize=7, ncol=3)
    fig.suptitle("Step 10: cost of the accuracy target (sigma(R)/R = target/9 per resistor)"); fig.tight_layout()
    fig.savefig(f"{FIG}/step10_area.png", dpi=120); plt.close(fig)

    if os.path.exists(f"{OUT}/step10_trnoise.txt"):
        d = np.loadtxt(f"{OUT}/step10_trnoise.txt", usecols=(2, 3, 4))
        fig, a = plt.subplots(figsize=(6.5, 4.4))
        a.loglog(d[:, 0], d[:, 1] * 1e6, "o-", label="transient noise (trnoise sources, 4kTR)")
        a.loglog(d[:, 0], d[:, 2] * 1e6, "s--", label=".noise, same circuit (resistor thermal)")
        a.set_xlabel("R0 [Ohm]"); a.set_ylabel("rms noise on h [uV]"); a.grid(alpha=.3, which="both"); a.legend(fontsize=8)
        a.set_title("ideal resistors and op-amps, C_line 200 fF, C1 = tau/(2 R0)"); fig.tight_layout(); fig.savefig(f"{FIG}/step10_trnoise.png", dpi=120)


def pool(fn, args):
    with Pool(4) as p:
        return p.map(fn, args, chunksize=1)


if __name__ == "__main__":
    st = sys.argv[1]
    if st.endswith("_cf"):                                       # ASSUMPTION: CF = 0.1 pF, fixed for every R0 (value shown to
        CF, SUF, st = 0.1e-12, "_cf", st[:-3]                    # settle rhigh 5 %, 100 kOhm in step10_diag_cf.py)
    if st == "size":
        size()
    elif st == "opload":
        opload()
    elif st == "nominal":
        rs = pool(nominal_one, [(d, T, R0, CL) for d in DEVS for T in TARGETS for R0 in R0S for CL in CLS])
        with open(f"{OUT}/step10_nominal{SUF}.txt", "w") as f:
            f.write("# state dev target R0[Ohm] C_line[F] t_end[s] h_end[V] err=(h_end-0.18)/0.13 err_ideal_opamps overshoot/step "
                    "ts5%[s] ts1%[s] ts0.1%[s] pp_last10%/step max|v(f1)|[V]\n")
            for r in rs:
                f.write(f"{r['state']} {r['dev']} {r['T']:g} {r['R0']:g} {r['CL']:g} {r['t_end']:.4g} {r['hend']:.6f} {r['err']:+.5f} "
                        f"{r['err_ideal']:+.6f} {r['over']:.4f} {r['ts5']:.4g} {r['ts1']:.4g} {r['ts01']:.4g} {r['pptail']:.3g} {r['fmax']:.4f}\n")
    elif st == "mc":
        args = [(d, T, R0, oa, s) for d in DEVS for T in TARGETS for R0 in R0S for oa in ["cmos", "ideal"] for s in range(1, NMC + 1)]
        rs = pool(mc_one, args)
        with open(f"{OUT}/step10_mc.txt", "w") as f:
            f.write("# dev target R0[Ohm] opamp seed err=(h*-0.18)/0.13  (res_typ_mismatch + mos_tt_mismatch, mm_ok=1)\n")
            for r in rs:
                f.write(f"{r[0]} {r[1]:g} {r[2]:g} {r[3]} {r[4]} {r[5]:+.6e}\n")
    elif st == "noise":
        rs = pool(noise_one, [(d, T, R0) for d in DEVS for T in TARGETS for R0 in R0S])
        with open(f"{OUT}/step10_noise{SUF}.txt", "w") as f:
            f.write("# dev target R0[Ohm] onoise_total(1 kHz..10 GHz)[V rms] at v(h_h1), CMOS op-amps, C_line 200 fF\n")
            for r in rs:
                f.write(f"{r[0]} {r[1]:g} {r[2]:g} {r[3]:.5e}\n")
    elif st == "trnoise":
        rs = pool(trnoise_one, [("rppd", 0.01, R0) for R0 in R0S])
        with open(f"{OUT}/step10_trnoise.txt", "w") as f:
            f.write("# case(unused) R0[Ohm] sigma_h_transient[V] sigma_h_.noise(1 kHz..1/(2NT))[V]  ideal R (thermal only), ideal op-amps, C_line 200 fF\n")
            for r in rs:
                f.write(f"{r[0]} {r[1]:g} {r[2]:g} {r[3]:.5e} {r[4]:.5e}\n")
    elif st == "plot":
        plot()
    else:
        raise SystemExit(__doc__)
