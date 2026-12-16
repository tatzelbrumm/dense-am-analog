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


def run(sub, name, net):
    d = os.path.join(SIM, sub); os.makedirs(d, exist_ok=True)
    if not os.path.exists(os.path.join(d, ".spiceinit")):
        shutil.copy(SPICEINIT, os.path.join(d, ".spiceinit"))
    open(os.path.join(d, name + ".cir"), "w").write(net)
    p = subprocess.run(["ngspice", "-b", name + ".cir"], cwd=d, capture_output=True, text=True, timeout=900)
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
def build(dev, T, R0, CL, opamp="cmos", mm=False, stim="step", t0=0.0, extra=""):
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
    mmok = " mm_ok=1" if mm else ""

    def sub(m):
        name, a, b, val = m.group(1), m.group(2), m.group(3), float(m.group(4))
        W, L, _, _ = G[(dev, T, rkey(val))]
        return f"X{name} {a} {b} vsso {dev} w={W:.6g}u l={L:.6g}u{mmok}"
    net = re.sub(r"^(R\d+_h1|Rx_h1_\d) (\S+) (\S+) ([0-9.eE+-]+)$", sub, net, flags=re.M)
    return net + extra


def settle(t, h, x):
    he = h[-1]; bad = np.nonzero(np.abs(h - he) > x * STEP)[0]
    return np.nan if len(bad) == 0 else t[min(bad[-1] + 1, len(t) - 1)]


def nominal_one(a):
    dev, T, R0, CL = a
    tag = f"nom_{dev}_{T:g}_{R0:g}_{CL*1e15:g}f"
    t_end = 80 * TAU
    for ext in range(3):                                         # t_end up to 100 x the base window
        t0 = 0.05 * t_end; fn = os.path.join(SIM, "nom", tag + ".txt")
        net = build(dev, T, R0, CL, t0=t0, extra=(
            f".options reltol=1e-5\n.control\ntran {t_end/20000:.4g} {t_end:.6g} 0 {t_end/20000:.4g}\n"
            f"linearize v(h_h1) v(f1)\nwrdata {fn} v(h_h1) v(f1)\n.endc\n.end\n"))
        run("nom", tag, net)
        a_ = np.loadtxt(fn); t = a_[:, 0] - t0; h = a_[:, 1]; f = a_[:, 3]
        tail = h[t > 0.9 * (t_end - t0)]
        if np.ptp(tail) < 0.1 * min(TARGETS) * STEP:            # settled to 1e-4 of the step over the last 10 %
            state = "settled"; break
        if abs(tail[-1] - tail[0]) < 0.9 * np.ptp(tail):        # not monotone over the last 10 % -> ringing/oscillation
            state = "oscillating"; break
        state = "slow"; t_end *= 10
    pp_tail = np.ptp(tail)
    m = t > 0
    ov = (h[m].max() - h[-1]) / STEP
    res = dict(state=state, dev=dev, T=T, R0=R0, CL=CL, t_end=t_end, hend=h[-1], err=(h[-1] - TARGET) / STEP, over=ov,
               ts5=settle(t[m], h[m], 0.05), ts1=settle(t[m], h[m], 0.01), ts01=settle(t[m], h[m], 0.001),
               pptail=pp_tail / STEP, fmax=np.abs(f).max())
    # decimated waveform kept (<= 1500 points), full file removed
    k = max(1, len(t) // 1500)
    np.savetxt(os.path.join(SIM, "nom", tag + ".txt"), np.c_[t[::k], h[::k], f[::k]], fmt="%.6e",
               header="t-t0[s] v(h_h1)[V] v(f1)[V]  (decimated)")
    # ideal op-amps, same resistors: resistor-only systematic error
    o = run("nom", tag + "_ideal", build(dev, T, R0, CL, opamp="ideal", stim="dc",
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
    fn = os.path.join(SIM, "noise", tag + ".txt")
    net = build(dev, T, R0, 200e-15, stim="dc", extra=(
        f".control\nnoise v(h_h1) Vg1 dec 20 1k 10G\nsetplot noise1\nwrdata {fn} onoise_spectrum\n"
        f"setplot noise2\necho NTOT $&onoise_total\n.endc\n.end\n"))
    o = run("noise", tag, net)
    return (dev, T, R0, float(re.search(r"NTOT (\S+)", o).group(1)))


def trnoise_one(a):
    """Transient noise: ngspice simulates device noise only in .noise (small signal); in .tran only independent sources
    with trnoise() are noisy. So: every PDK resistor gets a series source with white density 4kTR (thermal only, flicker
    of the resistors not included), NA = sqrt(4kTR/(2 NT)) (calibrated: one-sided S = 2 NT NA^2, sims/step10probe/tn.cir).
    Op-amp noise: not included (MOS devices are noiseless in .tran). Compare with .noise of the same circuit with the
    op-amps replaced by ideal (noiseless) VCVS -> resistor thermal + resistor flicker only."""
    dev, T, R0 = a
    tag = f"trn_{dev}_{T:g}_{R0:g}"
    NT = TG / 5; t_end = 400 * TAU
    net = build(dev, T, R0, 200e-15, opamp="ideal", stim="dc")
    out = []
    for l in net.splitlines():
        m = re.match(r"^X(R\S+) (\S+) (\S+) vsso", l)
        if m:
            R = rkey(float({**{f"R{n}_h1": 2 * R0 for n in range(2, 11)}, "R1_h1": R0,
                            **{f"Rx_h1_{i+1}": R0 / XI[i] for i in range(3)}}[m.group(1)]))
            na = np.sqrt(4 * K_B * TEMP_K * R / (2 * NT))
            out.append(l.replace(f" {m.group(3)} vsso", f" n_{m.group(1)} vsso"))
            out.append(f"Vn_{m.group(1)} n_{m.group(1)} {m.group(3)} dc 0 trnoise({na:.5g} {NT:.5g} 0 0)")
        else:
            out.append(l)
    fn = os.path.join(SIM, "trnoise", tag + ".txt")
    out = "\n".join(out) + (f"\n.options temp=27\n.control\ntran {NT:.4g} {t_end:.5g} 0 {NT:.4g} uic\n"
                            f"linearize v(h_h1)\nlet x = v(h_h1)[{int(50*TAU/NT)},length(v(h_h1))-1]\n"
                            f"let m = mean(x)\nlet sd = sqrt(mean((x-m)*(x-m)))\necho TRN $&sd\n.endc\n.end\n")
    o = run("trnoise", tag, out)
    sd = float(re.search(r"TRN (\S+)", o).group(1))
    o2 = run("trnoise", tag + "_ac", build(dev, T, R0, 200e-15, opamp="ideal", stim="dc", extra=(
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


def pool(fn, args):
    with Pool(4) as p:
        return p.map(fn, args, chunksize=1)


if __name__ == "__main__":
    st = sys.argv[1]
    if st == "size":
        size()
    elif st == "opload":
        opload()
    elif st == "nominal":
        rs = pool(nominal_one, [(d, T, R0, CL) for d in DEVS for T in TARGETS for R0 in R0S for CL in CLS])
        with open(f"{OUT}/step10_nominal.txt", "w") as f:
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
        with open(f"{OUT}/step10_noise.txt", "w") as f:
            f.write("# dev target R0[Ohm] onoise_total(1 kHz..10 GHz)[V rms] at v(h_h1), CMOS op-amps, C_line 200 fF\n")
            for r in rs:
                f.write(f"{r[0]} {r[1]:g} {r[2]:g} {r[3]:.5e}\n")
    elif st == "trnoise":
        rs = pool(trnoise_one, [("rppd", 0.01, R0) for R0 in R0S])
        with open(f"{OUT}/step10_trnoise.txt", "w") as f:
            f.write("# dev target R0[Ohm] sigma_h_transient[V] sigma_h_.noise(1 kHz..1/(2NT))[V]  ideal op-amps, C_line 200 fF\n")
            for r in rs:
                f.write(f"{r[0]} {r[1]:g} {r[2]:g} {r[3]:.5e} {r[4]:.5e}\n")
    else:
        raise SystemExit(__doc__)
