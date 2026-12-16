"""Step 9a: characterize the SG13G2 op-amp of scripts/cmos_opamp.py at 27 degC, tt corner.

Open-loop AC: unity-gain loop closed at DC through L = 1 GH (out -> inm), AC stimulus through C = 1 F into inm
(loop open for f >> 1/(2 pi sqrt(LC))). inp = 0 (= V_REF). Load: R_L = 6.7 kOhm to 0 (= U1's load R1 || R6 = 10k || 20k) and C_L = 0.1 pF.
Slew/settling: unity-gain buffer (out tied to inm), same load, input step 0 -> +0.3 V and back, 1 ns edges.
"""
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import run, read_wrdata, OUT, FIG
from cmos_opamp import opamp_cmos, SUPPLY

net = "* step9 op-amp open-loop AC\n" + SUPPLY + opamp_cmos() + """
XA out inm inp opamp_cmos_pins
"""
# pin order of the subckt is (inm inp out)
net = "* step9 op-amp open-loop AC\n" + SUPPLY + opamp_cmos() + f"""
Vinp inp 0 0
XA inm inp out opamp_cmos
LFB out inm 1G
CIN inm acin 1
VAC acin 0 DC 0 AC 1
RL out 0 6.7k
CL out 0 0.1p
.control
op
print v(out) v(inm) v(xa.x1) v(xa.x2) v(xa.tail) v(xa.vbp) i(VDDO)
print v(out) v(xa.x2) v(xa.tail) i(VDDO) > {OUT}/step9_opamp_op.txt
ac dec 50 10 10G
wrdata {OUT}/step9_opamp_ac.txt v(out)
.endc
.end
"""
run("step9", "step9_opamp_ac", net)
a = np.loadtxt(f"{OUT}/step9_opamp_ac.txt")      # complex: freq, re, (freq), im
f, H = a[:, 0], -(a[:, 1] + 1j * a[:, 2])   # stimulus enters inm: v(out)/v(ac) = -A, so A = -H
mag = 20 * np.log10(np.abs(H)); ph = np.unwrap(np.angle(H)) * 180 / np.pi
A0 = np.abs(H[0]); i = np.nonzero(mag < 0)[0][0]
fu = np.interp(0, [mag[i], mag[i - 1]], [f[i], f[i - 1]]); pm = 180 + np.interp(fu, f, ph)
f3 = f[np.nonzero(mag < mag[0] - 3)[0][0]]

net2 = "* step9 op-amp unity-gain step\n" + SUPPLY + opamp_cmos() + f"""
Vin inp 0 PWL(0 0 20n 0 21n 0.3 220n 0.3 221n 0)
XA out inp out opamp_cmos
RL out 0 6.7k
CL out 0 0.1p
.control
tran 0.05n 420n
wrdata {OUT}/step9_opamp_step.txt v(out) v(inp)
.endc
.end
"""
run("step9", "step9_opamp_step", net2)
d = read_wrdata(f"{OUT}/step9_opamp_step.txt", ["out", "inp"]); t, vo = d["x"], d["out"]
dv = np.gradient(vo, t); sr_p, sr_n = dv[(t > 20e-9) & (t < 120e-9)].max(), -dv[(t > 220e-9) & (t < 320e-9)].min()
def ts(t0, t1, vfin, x=0.01):
    sel = (t > t0) & (t < t1); tt, vv = t[sel], vo[sel]
    bad = np.nonzero(np.abs(vv - vfin) > x * 0.3)[0]; return tt[bad[-1] + 1] - t0
vf_hi = vo[(t > 200e-9) & (t < 220e-9)].mean(); vf_lo = vo[(t > 400e-9)].mean()
lines = [f"DC open-loop gain A0 = {A0:.1f} ({20*np.log10(A0):.1f} dB), f_-3dB = {f3:.4g} Hz",
         f"unity-gain frequency (GBW) = {fu/1e6:.2f} MHz, phase margin = {pm:.1f} deg",
         f"slew rate (unity-gain buffer, 0.3 V step) = +{sr_p/1e6:.1f} / -{sr_n/1e6:.1f} V/us",
         f"1% settling: rising {ts(20e-9, 220e-9, vf_hi)*1e9:.1f} ns, falling {ts(220e-9, 420e-9, vf_lo)*1e9:.1f} ns; "
         f"buffer output at 0.3 V input = {vf_hi:.5f} V, at 0 V = {vf_lo:.5f} V",
         "operating point: " + open(f"{OUT}/step9_opamp_op.txt").read().replace("\n", "; ")]
open(f"{OUT}/step9_opamp_summary.txt", "w").write("\n".join(lines) + "\n"); print("\n".join(lines))

fig, ax = plt.subplots(1, 3, figsize=(15, 4))
ax[0].semilogx(f, mag); ax[0].set_ylabel("|A| [dB]"); ax[0].axhline(0, color="k", lw=.5)
ax[1].semilogx(f, ph); ax[1].set_ylabel("phase [deg]"); ax[1].axvline(fu, color="k", ls=":")
for a_ in ax[:2]: a_.set_xlabel("f [Hz]"); a_.grid(alpha=.3, which="both")
ax[0].set_title(f"open loop: A0 = {20*np.log10(A0):.1f} dB, GBW = {fu/1e6:.1f} MHz"); ax[1].set_title(f"PM = {pm:.1f} deg")
ax[2].plot(t * 1e9, d["inp"], "k:", label="input"); ax[2].plot(t * 1e9, vo, label="output"); ax[2].legend(fontsize=8)
ax[2].set_xlabel("t [ns]"); ax[2].set_ylabel("V (rel. V_REF)"); ax[2].set_title("unity-gain buffer, R_L 6.7k, C_L 0.1 pF"); ax[2].grid(alpha=.3)
fig.tight_layout(); fig.savefig(f"{FIG}/step9_opamp.png", dpi=120)

# ---- input common-mode range: unity-gain buffer, DC sweep of the input, same load
net3 = "* step9 op-amp buffer DC sweep\n" + SUPPLY + opamp_cmos() + f"""
Vin inp 0 0
XA out inp out opamp_cmos
RL out 0 6.7k
.control
dc Vin -0.35 0.85 2m
wrdata {OUT}/step9_opamp_dcsweep.txt v(out)
.endc
.end
"""
run("step9", "step9_opamp_dcsweep", net3)
d = read_wrdata(f"{OUT}/step9_opamp_dcsweep.txt", ["out"]); vin, vout = d["x"], d["out"]
slope = np.gradient(vout, vin); ok = vin[slope > 0.95]
line = (f"unity-gain buffer, R_L = 6.7 kOhm: d(out)/d(in) > 0.95 for input {ok.min():+.3f} .. {ok.max():+.3f} V rel. V_REF "
        f"({ok.min()+0.35:.3f} .. {ok.max()+0.35:.3f} V above VSS); |out - in| at in = 0, +0.2 V: "
        f"{abs(np.interp(0, vin, vout)):.2e}, {abs(np.interp(0.2, vin, vout) - 0.2):.2e} V")
open(f"{OUT}/step9_opamp_summary.txt", "a").write(line + "\n"); print(line)
