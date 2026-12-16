# LOG

Running log of the task in `TASK.md`. One entry per step. All times are session dates (2026-12-16).

## 2026-12-16 — Step 0: environment check

Commands (run from repo root unless stated):

```
grep -E "_OK|_FAILED|SETUP_DONE|DANGLING" /foss/setup.log
echo $PDK_ROOT $PDK
command -v ngspice
ngspice --version
git -C /foss/pdks/IHP-Open-PDK rev-parse HEAD
ls /foss/pdks/ihp-sg13g2/libs.tech/ngspice/osdi/
cp /foss/pdks/ihp-sg13g2/libs.tech/ngspice/.spiceinit sims/smoke/
cd sims/smoke && ngspice -b npn13G2_op.cir && ngspice -b nmos_op.cir
```

Results:

- `/foss/setup.log`: `TOOLS_OK`, `PIP_OK`, `PDK_OK`, `PDK_DANGLING_LINKS libs.tech 0`, `PDK_DANGLING_LINKS libs.ref 0`,
  `APT_OK`, `OSDI_COMPILED_OK 27s`, `CACE_OK`, `SETUP_DONE ihp-sg13g2 35s`. No `_FAILED`. -> pass.
- `PDK_ROOT PDK` = `/foss/pdks ihp-sg13g2` -> pass.
- ngspice: `/usr/local/bin/ngspice`, `ngspice-47`, creation date Fri Oct 30 17:16:00 UTC 2026, compiled with KLU.
- IHP-Open-PDK HEAD: `df4c5054ee8ca481c3eb873687274f28cdb50b1e` -> matches expected.
- OSDI directory: `cap_cmomf.osdi cap_cmomi.osdi mosvar.osdi psp103.osdi psp103_nqs.osdi r3_cmc.osdi`.
- Python: 3.13.18 at `/usr/local/bin/python3`, numpy 2.5.3, matplotlib 3.11.2. scipy not installed (not needed; fits use numpy).
- Smoke test (27 degC, `hbt_typ`, `mos_tt`):

| Device | Bias | Quantity | Simulated | Reference | Match |
|---|---|---|---|---|---|
| `npn13G2` Nx=1 | I_B = 1 uA, V_CE = 1.2 V, bn = 0 | V_BE | 0.856024 V | 0.856 V | yes |
| | | I_C | 680.19 uA | 680 uA | yes |
| `sg13_lv_nmos` W=1u L=0.13u ng=1 | V_GS = 0.6 V, V_DS = 1.2 V, bulk = 0 | I_D | 24.02 uA | 24 uA | yes |

Raw output: `sims/out/smoke_npn13G2.txt`, `sims/out/smoke_nmos.txt`.

Assumptions:

- `.spiceinit` is copied into every simulation directory (it loads the OSDI files and sets `sourcepath`, so `.lib cornerHBT.lib` resolves).
- Smoke test npn: `XQ1 c b 0 0 npn13G2 Nx=1`, i.e. emitter and `bn` both at node 0. Base driven by an ideal 1 uA current source.
- Smoke test nmos: source and bulk at node 0.

## 2026-12-16 — Step 1: TeX source and netlists

Commands:

```
cd paper/src
curl -sSL -o 2512.15002.src https://arxiv.org/src/2512.15002     # HTTP 200, application/gzip, 551273 bytes
sha256sum 2512.15002.src   # 450c5cf694de96785a9cac0a36ba8efb605a0c6241fbe08c070750487b3247ec
mkdir -p unpacked && tar xzf 2512.15002.src -C unpacked
grep -n -i "spice\|netlist\|verbatim\|lstlisting\|\\\\section\|\\\\subsection\|appendix" unpacked/main.tex
sed -n 455,469p unpacked/main.tex > ../../sims/original/single_neuron_appA3.cir
pdftoppm -png -r 150 / -r 700 unpacked/circuits/*.pdf ...   # to read the schematics (scratch only)
```

Result:

- Tarball: `main.tex`, `refs.bib`, `00README.json`, `circuits/*.pdf` (5 schematics), `figures/*.pdf`.
- **One** SPICE netlist: `main.tex` lines 455-469 (Appendix A.3), copied verbatim to `sims/original/single_neuron_appA3.cir`.
  Provenance and designator table in `sims/original/README.md`.
- The netlist has no component values ("omitted for brevity"), no `opamp` subcircuit, no analysis card, no `.end`.
- The XOR circuit (Appendix C) exists only as a schematic PDF; its values are Table 1 (main.tex 513-532):
  R_F = 1 kOhm, R_T = 1 Ohm, R_1 = 1 Ohm, R_2..R_8 = 10 kOhm, R_S = 40 Ohm, C = 10 uF, a_3 = 0, b_1 = 0, b_2..b_4 = -1 V.
  Read from the schematic: V_CC = 5 V, I_EE = 25 mA, BJTs `2N5088`, R9/R10 per neuron = 3 Ohm/1 kOhm (neuron 1), 2 kOhm/1 kOhm (neurons 2-4).
- No model card for `2N5088` in the tarball.

Finding (flagged, see "Decision" below): **the netlist's resistor designators differ from Fig. 7 and the equations.**
Six resistors are permuted (netlist R2=fig R10, R3=R9, R7=R8, R8=R2, R9=R3, R10=R7); R1, R4, R5, R6, C1 agree.
Node-by-node comparison shows the **topology is identical**: every resistor connects the same two nets in both.

Decision: TASK.md says to stop and ask if "the paper's netlist and the paper's equations disagree". I judged that a
designator renumbering with identical connectivity is not a disagreement about the circuit, because both describe the same
network and lead to the same Eq. (28). I continue, use the **figure/equation designators** everywhere in reports, and keep the
netlist's own names only in `sims/original/` and `sims/ngspice/`. This is an assumption the owner should confirm.

Assumptions:

- Op-amp pin order (inverting, non-inverting, output), deduced from the netlist's own node names `u2-`, `u3+`, `u3-`.
- `V§b_µ` is LTspice's encoding of a voltage source named `b_µ`.

## 2026-12-16 — Step 2: run the original netlist in ngspice

ngspice version: `ngspice-47` (`/usr/local/bin/ngspice`, creation date Fri Oct 30 17:16:00 UTC 2026).

Commands:

```
cd sims/original && cp /foss/pdks/ihp-sg13g2/libs.tech/ngspice/.spiceinit . && ngspice -b single_neuron_appA3.cir
cd sims/ngspice  && cp /foss/pdks/ihp-sg13g2/libs.tech/ngspice/.spiceinit . && ngspice -b single_neuron_appA3_ngspice.cir
```

As-is result (`sims/out/step2_original_asis.log`): fails.
`Error: unknown subckt: xu1 f_u h_u m_u opamp aol=100k gbw=10meg`, then `incomplete or empty netlist`.
Also: ngspice took line 1 `R1 f_µ m_µ` as the **title line** (`Circuit: r1 f_µ m_µ`), so R1 was silently dropped.

Changes in `sims/ngspice/single_neuron_appA3_ngspice.cir`, line by line (netlist designators):

1. New line 1: title comment `* single_neuron_appA3_ngspice.cir: ...`. Reason: SPICE line 1 is always the title; without it R1 is lost.
2. Component values appended (paper gives none). Taken from Table 1 (XOR) in figure designators, mapped to netlist names:
   - `R1 f_µ m_µ 1` (fig R1 = R_1 = 1 Ohm)
   - `R2 u2- 0 1k` (fig R10 = 1 kOhm, XOR hidden neuron 2: R56)
   - `R3 s_µ u2- 2k` (fig R9 = 2 kOhm, XOR hidden neuron 2: R59) -> R9/R10 = 2
   - `R4 u3+ s_µ 10k`, `R5 u3+ 0 10k`, `R6 u3- m_µ 10k`, `R7 d_µ u3- 10k`, `R8 d_µ h_µ 10k`, `R9 u3+ N001 10k`, `R10 u3- 0 10k`
     (fig R4, R5, R6, R8, R2, R3, R7 = R_2..R_8 = 10 kOhm)
   - `C1 h_µ 0 10u` (C = 10 uF), `V§b_µ N001 0 -1` (b_2 = -1 V, XOR hidden neuron 2)
3. Added `.subckt opamp inm inp out Aol=100K GBW=10Meg` (LTspice's `opamp` is not available here). Body:
   `G1 0 x inp inm {Aol}` (I = Aol*(V(inp)-V(inm)) into node x), `Rp x 0 1`, `Cp x 0 {Aol/(2*pi*GBW)}` (pole at GBW/Aol = 100 Hz),
   `E1 out 0 x 0 1` (ideal buffer, 0 Ohm output). Pin order (inm, inp, out) as deduced in step 1.
4. Added `.control` block: `op`, `print` of all nodes, `tran 1m 300m uic`, `wrdata`. Added `.end`.
5. Not changed: `µ` and `§` characters (ngspice-47 accepts them; it maps `µ` to `u` in node names: `v(h_u)`).

Result (`sims/out/step2_ngspice.log`, `sims/out/step2_op.txt`, `sims/out/step2_tran.txt`):

- Runs without error.
- With nothing on the f_mu line (J_mu = 0), Eq. (26) gives d = b + (R9/R10) f = -1 + 2h, so the equilibrium is
  h = -b/(R9/R10 - 1) = 1 V. Simulated OP: h = 1.000140 V, f = 1.000130, m = 1.000130, s = 3.000300 (= 3 f),
  d = 1.000140, U3+ = 0.66677 (= (b+s)/3), U3- = 0.66676. All agree with hand analysis to 1.4e-4 (finite Aol = 1e5).
- Transient from h(0) = 0 (`uic`): R2 C1 dh/dt = b + h -> h(t) = 1 - exp(t/0.1 s). Simulated h(0.3 s) = -19.078 V,
  formula -19.086 V. The isolated neuron is **unstable** (pole at +(R9/R10 - 1)/(R2 C1)) because the self-path gain
  R9/R10 is not cancelled when no crossbar is attached. This is expected from Eq. (26), not a defect of the netlist.
- The op-amp loops themselves are stable with this pin order (a reversed U2 or U3 would diverge on the 1/GBW time scale, not on R2 C1).

Assumptions: values as listed above; single-pole op-amp model as listed (LTspice's actual `opamp.sub` not available, its body is assumed equivalent).

## 2026-12-16 — Step 3: C1 and C2

Command: `cd scripts && python3 step3_c1_c2.py` (writes `sims/step3/step3_{lin,tanh}.cir`, runs `ngspice -b` there).

Testbench (all values chosen here):

- Harness: `scripts/common.py` (run ngspice, read `wrdata`), `scripts/neuron.py` (Fig. 7 neuron, figure designators,
  element names suffixed with the neuron tag, e.g. `R9_h1`; op-amp pin order inverting, non-inverting, output).
- Ideal op-amp = `E1 out 0 inp inm 1e6` (VCVS, gain 1e6, no pole, no input current, 0 Ohm output).
- Hidden neuron h1, line node `f1`. R1 = 1 Ohm, R2..R8 = 10 kOhm, C1 = 10 uF (Table 1 values). b = 0.2 V.
- 3 crossbar resistors to 3 visible lines g1..g3. xi = [0.5, 1.0, 0.25] S -> R = 2, 1, 4 Ohm. R9/R10 = R1*sum(xi) = 1.75
  (R9 = 17.5 kOhm, R10 = 10 kOhm).
- Visible lines = ideal voltage sources `SIN(0.6 0.3 3)`, `SIN(0.3 0.4 7)`, `SIN(0.8 0.2 11)` (offset V, amplitude V, Hz).
  Assumption: a visible neuron holds its line at g_i through its own U1, so an ideal source is what the hidden neuron sees.
- Activation: `lin` (wire, as in the paper's netlist) and `tanh` (B-source `V = tanh(v(h_h1))`).
- Ammeters: 0 V source in series with R1 (`VR1_h1`, f1 -> R1 -> m), and with every crossbar resistor (`Vx_f1_h1_i`, into f1).
- `.ic v(h_h1)=0`, `tran 0.5m 1`.

Result (`sims/out/step3_{lin,tanh}_summary.txt`, `report/fig/step3_c1_c2.png`):

| Quantity | lin | tanh |
|---|---|---|
| max abs(v(f1) - f(h)) | 2.6e-6 V | 1.8e-6 V |
| max abs(m - (f - R1*J)) | 1.0e-8 V | 9.0e-9 V |
| max abs(J_R1 - J_crossbar) (current into U1-) | 9.2e-9 A | 5.8e-9 A |
| max abs(J_R1 - sum xi (g - f)) | 1.3e-8 A | 5.7e-9 A |
| range of J | -1.52 .. 0.85 A | -1.07 .. 0.85 A |

- v(line) - f(h) = 2.6e-6 V is the finite-gain error of U1 (|m| / 1e6). The 1e-8 residuals are the print precision of `wrdata`.
- C1 and C2 hold to numerical precision with ideal op-amps.
- Note: with the paper's normalization (R1 = 1 Ohm, R_T = 1 Ohm) the crossbar current is of order 1 A.

## 2026-12-16 — Step 4: C3, sweep of R9/R10

Command: `cd scripts && python3 step4_c3.py` (netlists in `sims/step4/`, 14 runs).

Setup: the step-3 neuron, but constant visible lines g = [0.6, 0.3, 0.8] V, b = 0.2 V, so sum xi g + b = 1.000 V.
R10 = 10 kOhm fixed, R9 = (1+eps) * 1.75 * 10 kOhm, eps = -10, -5, -1, 0, +1, +5, +10 %. Activations `lin` and `tanh`.
Per run: `.ic v(h_h1)=0`, `tran 0.5m 1.5`, then `op`. tau fit: least squares of ln|1 - h/h(1.5 s)| vs t for 5 ms < t < 500 ms.

Prediction (my derivation from Eq. (26) with R3..R8 equal; S = R1 * sum xi = 1.75, k = R9/R10 = (1+eps) S):
R2 C1 dh/dt = sum xi g + b + eps S f(h) - h. Linear f: h* = 1.0 V / (1 - eps S), tau = R2 C1 / (1 - eps S).

Result (`sims/out/step4_summary.txt`, `report/fig/step4_c3_sweep.png`):

| eps | R9/R10 | h* lin (sim) | h* lin (pred) | tau lin fit / pred [ms] | h* tanh (sim) |
|---|---|---|---|---|---|
| -10 % | 1.5750 | 0.85106 | 0.85106 | 85.11 / 85.11 | 0.87666 |
| -5 % | 1.6625 | 0.91953 | 0.91954 | 91.95 / 91.95 | 0.93583 |
| -1 % | 1.7325 | 0.98279 | 0.98280 | 98.28 / 98.28 | 0.98676 |
| 0 | 1.7500 | 0.99999 | 1.00000 | 100.00 / 100.00 | 0.99999 |
| +1 % | 1.7675 | 1.01780 | 1.01781 | 101.78 / 101.78 | 1.01342 |
| +5 % | 1.8375 | 1.09588 | 1.09589 | 109.59 / 109.59 | 1.06904 |
| +10 % | 1.9250 | 1.21210 | 1.21212 | 121.20 / 121.21 | 1.14267 |

- C3 confirmed: at eps = 0 the fixed point is sum xi g + b to 1e-5 (finite gain 1e6) and the self-term is cancelled.
- A ratio error eps leaves a residual self-feedback eps*S*f(h). Fixed-point error is about S*eps (here 1.75 % per 1 %),
  so the sensitivity grows with the row conductance sum. The loop becomes unstable when eps*S >= 1 (k >= S + 1).
- tanh: residual eps*S*tanh(h) is smaller because |tanh(h)| < |h|; the tau "prediction" for tanh is the small-signal value at h*,
  the fit is large-signal, hence up to 1 % difference.

Assumption: "R9/R10 = sum xi" is read as R9/R10 = R1 * sum xi (dimensionless; numerically equal for R1 = 1 Ohm as in Table 1).

## 2026-12-16 — Step 5: C4, time constant and fixed point

Command: `cd scripts && python3 step5_c4.py` (netlists `sims/step5/step5_{A,B,C,D}.cir`).

Setup: step-3 neuron, xi = [0.5, 1, 0.25] S, b = 0.2 V, ideal op-amps. Visible lines piecewise constant:
g = [0.6, 0.3, 0.8] V for 0 <= t < 1 s, g = [-0.2, 0.5, 0.4] V after (1 us edge). `.ic v(h_h1)=0`, `.options reltol=1e-6`,
`tran 0.2m 2 0 0.2m`. R9 = R10 * R1 * sum(xi) in every case.

| Case | R1 | R2 | C1 | f | Purpose |
|---|---|---|---|---|---|
| A | 1 Ohm | 10 kOhm | 10 uF | lin | baseline, Table 1 values |
| B | 1 Ohm | 10 kOhm | 10 uF | tanh | f must drop out |
| C | 1 Ohm | 47 kOhm | 1 uF | lin | R2 != R3..R8 (R2 is not in the equal-R condition) |
| D | 2 Ohm | 10 kOhm | 10 uF | lin | R1 normalization of xi |

Fit: per segment, h = h_inf + A exp(-(t-t0)/tau); golden-section search on tau, linear least squares for h_inf, A.

Result (`sims/out/step5_summary.txt`, `report/fig/step5_c4.png`):

| Case/seg | R2C1 [ms] | tau fit [ms] | h_inf fit [V] | sum xi g + b [V] | sum R1 xi g + b [V] |
|---|---|---|---|---|---|
| A1 / A2 | 100 | 99.9992 / 99.9992 | 0.999989 / 0.699993 | 1.0 / 0.7 | 1.0 / 0.7 |
| B1 / B2 | 100 | 99.9995 / 99.9995 | 0.999991 / 0.699993 | 1.0 / 0.7 | 1.0 / 0.7 |
| C1 / C2 | 47 | 46.9996 / 46.9996 | 0.999989 / 0.699993 | 1.0 / 0.7 | 1.0 / 0.7 |
| D1 / D2 | 100 | 99.9979 / 99.9979 | 1.799958 / 1.199972 | 1.0 / 0.7 | 1.8 / 1.2 |

- tau = R2 C1 within 2.1e-5 relative; fixed point within 42 uV (finite gain 1e6). Fit RMS residual <= 4.5e-8 V: h(t) is a single exponential.
- B: with exact cancellation f(h) drops out of the h dynamics; tanh gives the same tau and fixed point as linear.
- D: the weight the neuron applies is **R1 / R_mu_i** (dimensionless), not 1/R_mu_i in siemens. The paper's Eq. (31) holds
  numerically only because Table 1 sets R1 = 1 Ohm. Equivalently: xi in Eq. (31) is in units of 1/R1.
- Only R3 = R4 = ... = R8 is needed; R1 and R2 are free (R1 sets the weight scale, R2 C1 sets tau).

## 2026-12-16 — Step 6: C5, shared-emitter softmax block

Commands:

```
cd scripts && python3 step6_c5.py     # netlists sims/step6/, summary sims/out/step6_summary.txt
cd scripts && python3 step6_attr.py   # model variants sims/models/*_variants.*, netlists sims/step6attr/, sims/out/step6_attribution.txt
```

Model provenance:

- a. Paper's transistor: `2N5088` (App. C text and XOR schematic). The paper publishes no model card. Used the Fairchild
  Gummel-Poon card from the Qucs-S library (`library/Transistors.lib` line 422, https://raw.githubusercontent.com/ra3xdh/qucs_s/master/library/Transistors.lib,
  identical in Qucs/qucs master and develop), converted value for value to `sims/models/2N5088.mod` (conversion notes in its header).
  Key values: IS = 5.911 fA, NF = 1, BF = 1122, IKF = 14.92 mA, VAF = 62.37 V, RB = 10 Ohm, RE = 0, RC = 1.61 Ohm.
- b. `npn13G2` Nx=1 from `.lib cornerHBT.lib hbt_typ`, `bn` tied to 0 V (the lowest supply). VBIC card values for Nx=1:
  NF = 1.018, IKF = 2.25 mA, RE = 28.5 Ohm, RBX+RBI = 108 Ohm, RCX+RCI = 103.6 Ohm, VEF = 189 V, VER = 5.3 V, self-heating on (Rth = 11.3 kK/W).
- Checked: instance parameters override the subcircuit's internal `.param` (Nx=2 doubles I_C; `selft=0` sets the thermal node to 0).

Block (paper Fig. 8): 4 npn, common emitter node, ideal tail current I_EE to 0 V, R_C from V_CC to each collector, bases driven
by ideal sources V_B0 + h_mu. I_C measured by a 0 V source between V_CC and each R_C. h = [h1, +20 mV, 0, -20 mV], h1 swept
-150..+150 mV in 1 mV steps. beta_fit = least-squares slope of ln(I_C1/I_C3) vs (h1 - h3) over the whole sweep. V_T = kT/q with T = t + 273.15 K.

| Config | V_CC | R_C | I_EE | V_B0 | Why |
|---|---|---|---|---|---|
| 2N5088_paper | 5 V | 40 Ohm | 25 mA | 0 V | paper's XOR values (I_EE*R_S = 1 V) |
| 2N5088_100u | 5 V | 10 kOhm | 100 uA | 0 V | same 1 V swing, low current |
| npn13G2 | 1.5 V | 30 kOhm | 10 uA | 0.9 V | see tail-current choice below |

Tail-current choice for npn13G2 (10 uA): (1) well below IKF = 2.25 mA (high injection); (2) I_EE*RE = 0.29 mV = 1.1 % of V_T,
so emitter-resistance compression is small; (3) self-heating P ~ 10 uA * 1.2 V = 12 uW -> about 0.14 K; (4) far above the leakage/gmin
floor (below ~100 nA the low-current tail bends). Swing I_EE*R_C = 0.3 V (not the paper's 1 V) so that with V_CC = 1.5 V the
collectors stay >= 1.2 V > max base 1.05 V (no saturation) and V_CE <= ~1.3 V < vce_max = 1.6 V of the model card.

Result at 27 degC (`sims/out/step6_summary.txt`, `report/fig/step6_c5_softmax.png`):

| Config | 1/V_T [1/V] | beta_fit [1/V] | beta_fit*V_T | max abs(I_C/I_EE - softmax(h/V_T)) | sum I_C / I_EE |
|---|---|---|---|---|---|
| 2N5088_paper | 38.66 | 33.03 | 0.854 | 0.109 | 0.9974..0.9983 |
| 2N5088_100u | 38.66 | 38.53 | 0.997 | 0.0045 | 0.9974..0.9979 |
| npn13G2 | 38.66 | 37.72 | 0.976 | 0.0111 | 0.9987 |

Temperature (-20 / 27 / 85 degC; V_T = 21.815 / 25.865 / 30.863 mV):

| Config | beta_fit [1/V] | beta_fit*V_T |
|---|---|---|
| 2N5088_paper | 39.88 / 33.03 / 27.19 | 0.870 / 0.854 / 0.839 |
| 2N5088_100u | 45.71 / 38.53 / 32.28 | 0.997 / 0.997 / 0.996 |
| npn13G2 | 45.08 / 37.72 / 31.30 | 0.983 / 0.976 / 0.966 |

Attribution (`sims/out/step6_attribution.txt`, `report/fig/step6_c5_attribution.png`; mechanisms switched off in local model copies):

- 2N5088 at 25 mA: **high injection** (IKF = 14.9 mA) dominates: beta_fit*V_T = 0.88 at 18.7 mA, 0.996 with IKF off.
  RB/RC: < 0.01 effect. Early (VAF = 62 V, V_CE varies by I_C*R_C): 0.3 % at low current (0.9969 -> 0.9994 with VAF off).
- npn13G2 at low current (<= 10 uA): NF = 1.018 costs 1.8 % (0.9767 -> 0.994 with NF = 1), Early (mostly VER = 5.3 V,
  base-charge modulation by V_BE) costs 0.5 %. With all four off: 0.9998.
- npn13G2 above ~30 uA: **emitter/base/collector resistance** dominates (with R off: 0.98 up to 1.9 mA), high injection second
  (0.81 with IKF off vs 0.75 nominal at 1.87 mA). Self-heating partly cancels the compression (hotter, higher-current device gets steeper):
  nominal 0.745 with, 0.675 without self-heating at 1.87 mA; negligible at 10 uA (0.9751 vs 0.9741 at 13.7 uA).
- Base current: sum I_C / I_EE = 0.9987 (npn13G2, 10 uA), 0.997 (2N5088). This is a common scale error on all outputs, not a shape error.
- Collectors held at a fixed voltage (no V_CE modulation): 2N5088_100u error 4.5e-3 -> 2.8e-3; npn13G2 1.11e-2 -> 1.09e-2.

Observation (simulator/model): at a fixed V_BE = 0.85 V and V_CE = 1.2 V, `selft=1` raises the thermal node by 8.1 K but changes I_C by only
7e-5 relative, whereas raising the ambient by 8 K raises I_C by 16 %. I did not investigate further; it does not affect the chosen 10 uA point.

Assumptions: 2N5088 model card as above; ideal base drive (the paper buffers h_mu with op-amps); collector resistors ideal (no TC).

## 2026-12-16 — Step 7: C6, symmetric weights in a 3 visible x 2 hidden network

Command: `cd scripts && python3 step7_c6.py` (netlists `sims/step7/step7_{relax,excite}.cir`).

Also in this step: `scripts/neuron.py` activation placeholder changed from `x` to `{h}` (needed because `exp` contains `x`);
steps 3-5 rerun, summaries byte-identical except the label `tanh(x)` -> `tanh({h})` in `step5_summary.txt`.

Setup (values chosen here):

- 5 Fig. 7 neurons, ideal op-amps: visible v1..v3 (lines g1..g3, g = v, linear as in the paper's XOR), hidden h1, h2 (lines f1, f2,
  f = softmax(beta h), beta = 4 1/V, ideal B-source reading both hidden state nodes).
- xi = [[0.8, 0.3, 0.5], [0.2, 0.9, 0.4]] S, one resistor R_mu,i = R1/xi_mu,i per pair, 0 V ammeter at both ends.
- R1 = 1 Ohm, R2..R8 = R10 = 10 kOhm. R9/R10 = R1 * row sum (hidden: 1.6, 1.5), R1 * column sum (visible: 1.0, 1.2, 0.9).
- tau_v = 10 kOhm * 10 uF = 100 ms, tau_h = 10 kOhm * 2 uF = 20 ms. a = [0.1, -0.2, 0] V, b = [0, 0.1] V.
- Run R: `.ic` v = [1.0, -0.5, 0.3] V, h = [0.2, -0.3] V; `tran 0.2m 1 0 0.2m`, `reltol=1e-6`. Reference: Python RK4 (dt = 10 us) of
  tau_v dv/dt = xi^T f + a - v, tau_h dh/dt = xi g + b - h. Energy E = sum (v - a) g - L_v + sum (h - b) f - L_h - f^T xi g.
- Run X: bias sources replaced by `SIN(bias 0.6 V f)`, f = 3.1, 5.3, 7.7 Hz (visible), 11.3, 17.9 Hz (hidden). Weight matrices
  recovered by least squares from the R1 currents only: J_mu = sum_i W^h (g_i - f_mu), J_i = sum_mu W^v (f_mu - g_i).

Result (`sims/out/step7_summary.txt`, `report/fig/step7_c6.png`):

- Per resistor, current into the hidden line + current into the visible line = 0 exactly (both ammeters sit in one series branch,
  so this part is true by KCL, not a property of the neuron design).
- KCL at each neuron: J(R1) = sum of its crossbar currents to 1.4e-9 A.
- Recovered weights: W^h = W^v^T = xi; max |W^h - W^v^T| = 7.3e-10 S, max |W^h - xi| = 2.2e-10 S (regressor condition numbers 9..72).
- Network vs ODE: max state error 2.0e-5 V over 1 s. Energy decreases monotonically (largest sample-to-sample change -3.5e-8),
  E: -0.3224 -> -0.5915, matches the RK4 energy to 7e-7.
- C6 confirmed. Assumption: the hidden activation is an ideal softmax B-source, not the BJT block of step 6.

## 2026-12-16 — Step 8 (optional): single-pole op-amps, settling time of h

Command: `cd scripts && python3 step8_gbw.py` (48 netlists in `sims/step8/`).

Setup:

- U1, U2, U3 = `opamp_sp`: G = Aol into 1 Ohm || Cp (pole at GBW/Aol), ideal unity buffer, Aol = 1e5 (the paper's netlist value),
  GBW = 1, 10, 100 MHz. Neuron: R1 = 1 Ohm, R2..R8 = R10 = 10 kOhm, C1 = tau / 10 kOhm, linear f, b = 0.2 V.
- Two crossbars: xi = [0.4, 0.4, 0.2] S (S = R1 sum xi = 1, the paper's Table 2 assumption A_self = 1) and [0.5, 1, 0.25] S (S = 1.75).
- Stimulus: run starts at the DC point with g = 0; at t0 = 5 % of the run, g steps to [0.6, 0.3, 0.8] V (edge 1/(1000 GBW)).
- tau = R2 C1 = k * tau_GBW, tau_GBW = 1/(2 pi GBW) (paper Eq. (54) with A_self = 1), k = 0.3, 1, 2, 3, 5, 10, 20, 50.
- t_s(x): time after t0 after which |h - h_end| <= x |h_end - h_start| for good. Ideal op-amps: t_s(1 %) = 4.605 tau.

Result (`sims/out/step8_summary.txt`, `report/fig/step8_gbw.png`):

- No overshoot in any of the 48 runs; final value within 5e-5 (S = 1) / 1.1e-4 (S = 1.75) of sum xi g + b (Aol = 1e5).
- All results scale exactly with 1/GBW (t_s * GBW identical for 1, 10, 100 MHz).
- Shortest 1 % settling (tau -> 0.3 tau_GBW): S = 1: 6.47 us / 647 ns / 64.7 ns at 1 / 10 / 100 MHz; S = 1.75: 9.93 us / 993 ns / 99.3 ns.
  0.1 % settling: S = 1: 999 ns at 10 MHz; S = 1.75: 1531 ns at 10 MHz.
- With tau = 10 tau_GBW (the paper's "T_conv = 10 tau_min" with tau_min = tau_GBW): t_s(1 %) = 7.5 tau (S = 1), 9.7 tau (S = 1.75), i.e. 1.20 us and 1.55 us at 10 MHz.
  h follows the ideal first-order response within ~10 % of t_s only for tau >= ~20-50 tau_GBW.
- Mechanism (my derivation, checked): the self-term cancellation needs H2 = 1, but U2 (noise gain 1 + k) and U1 (noise gain 1 + S)
  have finite bandwidth, so near GBW a loop term (1+S) H1 (H2 - 1) H3 remains. Characteristic equation, x = s / (2 pi GBW):
  (1 + s tau)(1 + (1+S) x)^2 (1 + 3 x) + (1+S)^2 x = 0. Its slowest root matches the fitted tail time constant in all 48 runs
  to <= 0.15 % (e.g. 152.65 ns model vs 152.64 ns sim at 10 MHz, S = 1, tau = 0.3 tau_GBW). For large tau, tau_eff ~ tau + (1+S)^2 tau_GBW.
- Compared with the paper: Eq. (54) uses closed-loop gains 1 (U1), A_self (U2), ~1 (U3). The noise gains are 1 + S (U1), 1 + k (U2), 3 (U3),
  and the extra (1+S)^2 term is not in the paper. For a 10.7 MHz amplifier (paper Table 2, yen2020) the paper gives T_conv = 148.7 ns;
  this simulation gives >= 647 ns (1 %) for a single neuron step at 10 MHz. "Tens to hundreds of ns" needs GBW >= ~100 MHz here
  (64.7 ns at 100 MHz, S = 1). Slew rate and output current limits (paper Eqs. (55)-(57)) are not modeled.

Assumptions: single-pole op-amp with ideal output buffer; no slew-rate limit; no parasitic capacitance on crossbar lines; one hidden neuron with ideal visible sources (not a full network).

## 2026-12-16 — Report and rerun script

Commands:

```
pdftoppm -png -r 110 paper/src/unpacked/circuits/hidden_neuron_with_bias_labeled.pdf report/fig/paper_fig7_neuron
pdftoppm -png -r 90  paper/src/unpacked/circuits/softmax_hidden.pdf report/fig/paper_fig8_softmax
scripts/run_all.sh     # 19 s; all tracked outputs reproduced unchanged (git status showed only new files)
```

Result: `report/REPORT.md` (verdicts C1-C6, step 8), `scripts/run_all.sh` (reruns steps 0, 2-8, and step 9 if `scripts/step9_cmos.py` exists).

## 2026-12-16 — Step 9 (optional): SG13G2 transistor-level op-amp in one hidden neuron

Commands:

```
cd sims/step9 && ngspice -b char_mos.cir      # sg13_lv_nmos/pmos I_D(V_GS), W = 1 um, L = 0.13/0.25/0.5/1 um, |V_DS| = 0.6 V
cd scripts && python3 step9_char.py           # op-amp AC, step, DC sweep -> sims/out/step9_opamp_summary.txt, report/fig/step9_opamp.png
cd scripts && python3 step9_cmos.py           # neuron, 3 op-amp models x 4 tau -> sims/out/step9_summary.txt, report/fig/step9_neuron.png
```

Device data used for sizing (tt, 27 degC, L = 0.5 um): NMOS gm/Id = 15 at V_GS = 0.36 V, 3.1 uA/um; gm/Id = 10 at 0.455 V, 9.8 uA/um.
PMOS gm/Id = 15 at |V_GS| = 0.45 V, 1.05 uA/um; gm/Id = 10 at 0.535 V, 2.9 uA/um.

Finding: in this PDK version the single-finger current density depends on finger width. At V_SG = 0.5 V, L = 0.5 um, |V_DS| = 0.6 V,
PMOS: 2.02 / 1.92 / 1.78 / 1.17 / 0.068 uA/um at W = 1 / 2 / 10 / 20 / 40 um; NMOS (V_GS = 0.5 V): 14.8 .. 27.1 uA/um for W = 1 .. 40 um.
With `ng` (w = total width), the density equals that of one finger of w/ng (w = 20u ng = 10 gives exactly the W = 2 um value).
Iteration 0 used single fingers up to 90 um: the 150 uA output stage carried 0.5 uA and the gain was 16 dB. All devices now use 2 um fingers.

Sizing choices (`scripts/cmos_opamp.py`), two-stage Miller, PMOS input pair (input CM range down to below V_REF):

- Supply 1.2 V: node 0 = V_REF, `vddo` = +0.85 V, `vsso` = -0.35 V (global nodes). V_REF = 0.35 V above VSS because a PMOS pair
  limits the upper CM. Bulks: NMOS to vsso, PMOS to vddo. Bias: ideal 10 uA sink per op-amp into a PMOS diode (assumption: ideal bias current).
- MPB 6u/0.5u (diode, 10 uA), MPT 24u/0.5u (tail, 40 uA), MP1/MP2 40u/1u (20 uA each, gm/Id ~ 15), MN3/MN4 4u/1u (mirror),
  MN5 32u/1u (8 x MN4, ~160 uA), MP7 90u/0.5u (15 x bias, 150 uA), Cc = 1 pF, Rz = 1.5 kOhm. All with 2 um fingers.
- Targets: GBW = gm1/(2 pi Cc) ~ 48 MHz, SR = 40 uA / 1 pF = 40 V/us.
- Iteration 1 (L = 0.5 um in the first stage, W1 = 20u, W3 = 2u, W5 = 16u): A0 = 43.2 dB, GBW = 36.5 MHz. First-stage L raised to 1 um.

Op-amp result (load 6.7 kOhm || 0.1 pF = U1's load R1 || R6; `sims/out/step9_opamp_summary.txt`):
A0 = 207.5 (46.3 dB, limited by the resistive load on stage 2), f_-3dB = 182 kHz, GBW = 37.0 MHz, PM = 88.5 deg,
SR +90 / -83 V/us (max dV/dt in a 0.3 V buffer step), 1 % settling of a 0.3 V buffer step 21.5 / 19.2 ns,
input range with buffer gain > 0.95: -0.23 .. +0.74 V rel. V_REF. Supply current 205 uA.
(An earlier PM printout of 275 deg was a sign error in my evaluation: the stimulus enters inm, so v(out)/v(ac) = -A. Fixed.)

Neuron (`scripts/step9_cmos.py`): R1 = 10 kOhm, crossbar 25k / 25k / 50k (xi' = R1/R = [0.4, 0.4, 0.2], S = 1), R2..R8 = R10 = R9 = 20 kOhm,
C1 = tau / 20 kOhm, linear f. Stimulus = step 8 x 0.25 (swing): g 0 -> [0.15, 0.075, 0.2] V, b = 0.05 V, target h = 0.18 V.
tau = k / (2 pi * 37.0 MHz), k = 1, 3, 10, 30. Op-amp models: `cmos`, `sp` (step 8 model with Aol = 207.5, GBW = 37.0 MHz), `ideal`.

| k | tau [ns] | t_s(1 %) cmos / sp / ideal [ns] | t_s(0.1 %) cmos / sp [ns] | final error cmos / sp (rel. to step) |
|---|---|---|---|---|
| 1 | 4.3 | 168.4 / 175.6 / 19.9 | 252.6 / 269.9 | -1.35 % / -4.48 % |
| 3 | 12.9 | 193.6 / 202.1 / 59.6 | 292.2 / 307.6 | -1.35 % / -4.48 % |
| 10 | 43.0 | 312.2 / 312.9 / 198.2 | 466.6 / 468.9 | -1.35 % / -4.48 % |
| 30 | 129.0 | 693.9 / 682.0 / 594.4 | 1036.2 / 1018.8 | -1.35 % / -4.48 % |

- Settling of the transistor-level neuron agrees with the single-pole model within 5 % (1 % criterion) for all four tau.
  The step-8 mechanism (self-term mismatch near GBW) carries over: floor ~170 ns at GBW = 37 MHz (6.5/GBW = 176 ns predicted).
- Static error: cmos -1.35 %, sp -4.48 %. The sp model uses the 6.7 kOhm-load gain (207.5) for all three op-amps; U2 and U3
  see lighter loads in the neuron and so have more gain. At k = 1 the cmos response shows a small ringing (30-60 ns) not present in sp.
- All node voltages stay within -0.03 .. +0.36 V rel. V_REF, inside the op-amp's input and output range.

## 2026-12-16 — Owner decision: netlist designators

The owner confirmed that the permuted resistor designators of the App. A.3 netlist (identical connectivity to Fig. 7) are a
renumbering, not a netlist/equation disagreement. The step-1 assumption stands; `report/REPORT.md` finding 1 updated accordingly.

## 2026-12-16 — Chat log and record directory

Request (owner): keep chat logs and logs up to date, following the existing drill.

Precedent found: `tatzelbrumm/claude-cloud-config` (public; cloned read-only to `/home/user/tatzelbrumm/claude-cloud-config`),
branch `sudel_buecher` at `331a15f`: `CLAUDE.md` (chat-log rule) and `sudelbuecher/chatlog_tools/`.

Commands:

```
git -C /home/user/tatzelbrumm/claude-cloud-config show origin/sudel_buecher:sudelbuecher/chatlog_tools/<f> > sudelbuecher/chatlog_tools/<f>   # 4 files, unchanged
cp ~/.claude/projects/-home-user-dense-am-analog/6b19055b-dbd1-5554-ac3c-ea1e2add146b.jsonl /var/tmp/transcripts/
python3 sudelbuecher/chatlog_tools/build_chatlog.py /var/tmp/transcripts/6b19055b-....jsonl sudelbuecher/chatlog/2026-12-16_dense_am_analog_verification.md <header>
python3 sudelbuecher/chatlog_tools/verify_chatlog.py /var/tmp/transcripts/6b19055b-....jsonl sudelbuecher/chatlog/2026-12-16_dense_am_analog_verification.md
```

Result: 680 records, live path 395, 4 user turns, 35 texts, **missing 0**; 87 thinking blocks, 2721 40-char windows checked,
**found in the log 0**. No e-mail address in the log. The raw transcript is not committed (it contains the reasoning).

Deviations, stated:

- The record is in `sudelbuecher/` on this branch, not on an orphan `sudel_buecher` branch: this session may push only to
  `claude/optimistic-gates-l8ct5g`. Waiting for the owner's decision.
- File name `2026-12-16_dense_am_analog_verification.md` and header carry no model name: the cloud harness forbids model
  identifiers in pushed files (other than the commit trailer). The scheme's name pattern is `<date>_<model>_<topic>.md`.
- `session_chatlog.sh` not used (hard-coded Chipalooza "Branches" line); the two Python tools are called directly.

Also written: `sudelbuecher/notes/2026-12-16_impedance_window_study_proposal.md` (proposal only, not run; lists the fixed values and the
six choices that need the owner).

## 2026-12-16 — Record moved to orphan branch `sudel_buecher`

Owner's decision: "Create sudel_buecher".

Commands:

```
git worktree add --orphan -b sudel_buecher /home/user/dense-am-analog_sudelbuecher      # git 2.43.0
cp -r sudelbuecher /home/user/dense-am-analog_sudelbuecher/   # + .gitignore (__pycache__/) + CLAUDE.md (rules, adapted from claude-cloud-config sudel_buecher@331a15f)
# chat log rebuilt there from the transcript copy, header "Branches" line updated:
python3 sudelbuecher/chatlog_tools/build_chatlog.py /var/tmp/transcripts/6b19055b-....jsonl sudelbuecher/chatlog/2026-12-16_dense_am_analog_verification.md <header>
python3 sudelbuecher/chatlog_tools/verify_chatlog.py ...      # 5 user turns, 41 texts, missing 0; reasoning windows found 0
git commit; git push -u origin sudel_buecher                   # 197b929
git rm -r sudelbuecher                                          # on claude/optimistic-gates-l8ct5g
```

Also: `CLAUDE.md` (this branch) got a "Where the record lives" section pointing to `sudel_buecher`, as in claude-cloud-config's `CLAUDE.md`.
This is an edit to the owner's standing-instructions file; revert it if unwanted.

## 2026-12-16 — Step 10: impedance-window study (owner's choices)

Owner's answers to the six choices of `sudel_buecher:sudelbuecher/notes/2026-12-16_impedance_window_study_proposal.md`:
targets 0.1 / 1 / 5 %; PDK passives for R1..R10 and the crossbar (rsil, rppd, rhigh); C_line 50 / 200 / 500 fF (my
suggestion); Monte Carlo 100 runs; transient noise if possible.

Probe (sims/step10probe/, by hand):
- `.options seed=N` gives a new local-mismatch draw per ngspice run (res_typ_mismatch, mm_ok=1); without mm_ok, nsmm = 0.
- Mismatch law fitted from 6 geometries x 300 seeds (`python3 mc2.py`): sigma(dR/R) = A/sqrt(W L), A = 5.22 (rhigh),
  1.99 (rppd), 1.67 (rsil) %um; equals the library `rsh_*_mm`; w and l terms negligible.
- Body capacitance (`cap.cir`, 10 x 100 um, terminals shorted, AC 1 MHz): 96.3 fF for all three types -> 0.09 fF/um^2
  + 0.025 fF/um per side perimeter (model parameters cax, cpx; identical for rsil/rppd/rhigh in this PDK version).
- trnoise calibration (`tn.cir`): one-sided PSD S = 2 NT NA^2 (RC variance 5.08e-9 V^2 vs 5.00e-9 expected).

Script: `scripts/step10_impedance.py` (stages size, opload, nominal, mc, noise, trnoise). Chosen values (all stated in the
docstring): R1 = R0, crossbar R0/xi' (xi' = 0.4, 0.4, 0.2; S = 1), R2..R10 = 2 R0; R0 = 1k, 3k, 10k, 30k, 100k, 300k, 1M;
tau = R2 C1 = 10 tau_GBW = 43.0 ns, C1 ideal (ASSUMPTION; C1 does not enter the fixed point); step 9 op-amp and stimulus;
resistor bulk terminal bn -> vsso (substrate); 27 degC; tt. Sizing rule (ASSUMPTION, checked by MC): per-resistor
sigma = target/9; minimum area (A/sigma)^2 with L/W = R/Rsh, W >= 0.5 um (ASSUMPTION: minimum width = subckt default);
L corrected twice from simulated r_dc at 10 mV. Settling metric: |h - h_end| <= x * 0.13 V step; error = (h_end - 0.18 V)/0.13 V.
Transient window 80 tau, extended x10 up to twice if still drifting; "oscillating" if the last 10 % is not monotone.

Commands:

```
cd scripts
python3 step10_impedance.py size       # 252 geometries -> sims/out/step10_geometry.txt
python3 step10_impedance.py opload     # -> sims/out/step10_opload.txt
python3 step10_impedance.py nominal; python3 step10_impedance.py mc; python3 step10_impedance.py noise; python3 step10_impedance.py trnoise
```

First results:
- Op-amp open-loop DC gain vs load: 599 (1 GOhm), 265 (10 kOhm), 115 (3 kOhm), 44 (1 kOhm, cannot reach +0.18 V).
- rhigh, 0.1 %, R0 = 1 MOhm: each resistor 0.2 mm^2, 19 pF body capacitance vs C1 = 21.5 fF -> slow oscillation
  (~10 kHz, +-0.013 V around 0.184 V). First run with 4 window extensions was stopped by hand (would have run > 10 min);
  oscillation detection added.
- Two bugs fixed before the sweep: op-amp RZ (1.5 kOhm) was being replaced by a PDK resistor (substitution regex now
  only matches R<n>_h1 and Rx_h1_<i>); `echo` of v(h_h1) had 6 digits -> `print` with numdgt=10.

Step 10 results (sims/out/step10_*.txt, report/fig/step10_*.png, REPORT.md "Step 10"):
- Nominal sweep, 189 transients: 71 settled, 118 oscillating (~10 MHz). First chain run: one case (rhigh 1 %, 30 kOhm, 200 fF)
  hung in the 100x window (> 12 min CPU); chain stopped by hand, nominal_one changed to take all metrics from the stored decimated
  waveform (1500 points) and to stop at 600 s ("timeout"); rerun reused the 188 stored waveforms.
- Diagnostic `python3 step10_diag_cf.py` (rhigh 5 %, 100 kOhm, 50 fF): CMOS oscillates; single-pole model settles (338 ns to 1 %);
  CMOS + 0.1 pF across R1, R9, R8 settles (431 ns). ASSUMPTION-free conclusion: feedback resistors against op-amp input capacitance.
- MC (126 configurations x 100 seeds): resistor-only 3 sigma = 1.05..1.15 x target (target/9 rule slightly short);
  CMOS op-amps: sigma 5.1 %, mean -1.4 % (-22 % at R0 = 1 kOhm).
- .noise: 3 sigma = 0.2..1.1 % of the 0.13 V step.
- trnoise: first version (PDK resistors) > 7 min per run, stopped by hand; replaced by ideal resistors + 4kTR trnoise sources, compared
  with .noise of the same circuit: agreement within 5 % at R0 = 1k..1M (0.6 s per run).
- Total simulation time about 45 min wall clock on 4 cores (nominal 2 x ~20 min, MC ~8 min); over the TASK.md 30-min guideline,
  not stopped because the owner had approved the scope (100 MC runs). Stated here.

## 2026-12-16 — Step 10b: rerun with feedback capacitors (owner: "Rerun with Cf")

Change: CF across R1 (f1-m_h1), R9 (s_h1-u2m_h1), R8 (d_h1-u3m_h1), all three in each neuron.
ASSUMPTION: CF = 0.1 pF, fixed for every R0, device and target: the value that made rhigh 5 %, 100 kOhm settle in
`step10_diag_cf.py` (431 ns to 1 %). Not optimized per R0 (a TIA-style Cf ~ sqrt(C_in/(2 pi R_f GBW)) would shrink with R_f;
a fixed 0.1 pF over-compensates at high R0: R1 CF = 100 ns at 1 MOhm, 2.3 tau).
Not rerun: MC (Cf does not change the DC fixed point), opload, trnoise, size.

Commands:

```
cd scripts
python3 step10_impedance.py nominal_cf     # -> sims/step10/nom_cf/, sims/out/step10_nominal_cf.txt
python3 step10_impedance.py noise_cf       # -> sims/step10/noise_cf/, sims/out/step10_noise_cf.txt
python3 step10_impedance.py plot_cf        # -> sims/out/step10_summary_cf.txt, report/fig/step10_{accuracy,settling}_cf.png
```

Step 10b results (9 min 10 s wall clock): 189 transients; rppd and rhigh at 1 % / 5 % stable 1 kOhm..1 MOhm (exception rhigh 1 %,
500 fF, 100..300 kOhm); all 0.1 % cases except rsil/rppd 1..3 kOhm and rsil above 10 kOhm still oscillate (body capacitance 1..35 pF per
resistor). Fixed CF slows high R0: rppd 1 % ts1% 329 ns (10k) -> 5.4 us (1M). Window and numbers: sims/out/step10_summary_cf.txt, REPORT.md "Step 10b".

## 2026-12-16 — Owner's decision: no continuity-breaking offset cancellation

Owner: "don't implement an offset compensation that would break continuity for now" (no auto-zero phase, no chopping).
A question card (scheme / gain) was closed before it was answered; the card had "Ideal bound first" selected, superseded by the
message above, so it was not run. Nothing simulated in this step.
Written instead: `sudel_buecher:sudelbuecher/notes/2026-12-16_recall_level_evaluation_proposal.md`, a proposal to judge the
step 10 non-idealities by recall correctness (softmax shift invariance, gain error = beta rescaling, offsets = per-neuron
biases, beta sigma ~ 0.26 logit units) instead of fixed-point accuracy. Not run; three choices for the owner listed there.
