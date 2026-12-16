"""Step 10 diagnostic: why the uncompensated neuron oscillates above R0 ~ 10-30 kOhm.
Case rhigh, 5 % sizing, R0 = 100 kOhm, C_line = 50 fF (oscillates at ~10 MHz with the CMOS op-amps, step10_nominal.txt).
Variants: (a) the step 8 single-pole op-amp model (A0 = 207.5, GBW = 37 MHz; no input capacitance, no second pole) in place
of the CMOS op-amps; (b) CMOS op-amps plus feedback capacitors CF across R1 (f1-m), R9 (s-u2m) and R8 (d-u3m), CF = 0.1, 0.3,
1 pF. Same window (80 tau) and metrics as step10_impedance.nominal_one. Output: sims/out/step10_diag_cf.txt."""
import re, numpy as np
import step10_impedance as s
from neuron import OPAMP_SP
from common import OUT

dev, T, R0, CL = "rhigh", 0.05, 1e5, 50e-15
t_end = 80 * s.TAU; t0 = 0.05 * t_end
rows = []


def go(tag, opamp, mod):
    fn = f"{s.SIM}/diag/{tag}.txt"
    net = s.build(dev, T, R0, CL, opamp=opamp, t0=t0, extra=(
        f".options reltol=1e-5\n.control\ntran {t_end/20000:.4g} {t_end:.6g} 0 {t_end/20000:.4g}\n"
        f"linearize v(h_h1)\nwrdata {fn} v(h_h1)\n.endc\n.end\n"))
    s.run("diag", tag, mod(net))
    d = np.loadtxt(fn); t = d[:, 0] - t0; h = d[:, 1]; tail = h[t > 0.9 * t[-1]]; m = t > 0
    rows.append(f"{tag:14s} h_end={h[-1]:.5f} V  pp_last10%/step={np.ptp(tail)/s.STEP:.2e}  ts1%={s.settle(t[m], h[m], 0.01)*1e9:.0f} ns")


go("cmos", "cmos", lambda n: n)
go("sp", "ideal", lambda n: OPAMP_SP + re.sub(r"(XU\d_h1 \S+ \S+ \S+) opamp_ideal", r"\1 opamp_sp Aol=207.5 GBW=37e6", n))
for cf in [0.1e-12, 0.3e-12, 1e-12]:
    go(f"cmos_cf{cf*1e12:g}p", "cmos",
       lambda n, cf=cf: n[:n.rindex(".end")] + f"CF1 f1 m_h1 {cf:g}\nCF9 s_h1 u2m_h1 {cf:g}\nCF8 d_h1 u3m_h1 {cf:g}\n.end\n")
open(f"{OUT}/step10_diag_cf.txt", "w").write(f"# {dev} {T:g} R0={R0:g} C_line={CL:g}\n" + "\n".join(rows) + "\n")
print("\n".join(rows))
