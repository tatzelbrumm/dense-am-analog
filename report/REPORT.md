# Simulation check of the analog Dense Associative Memory neuron (arXiv:2512.15002)

Paper: M. G. Bacvanski, X. You, J. Hopfield, D. Krotov, "Dense Associative Memories with Analog Circuits",
arXiv:2512.15002 v1 (CC BY 4.0). Task: `TASK.md`. Step-by-step log with exact commands: `LOG.md`.

## Rerun everything

```bash
cd scripts && ./run_all.sh
```

Takes about 20 s. Needs ngspice-47, `PDK_ROOT=/foss/pdks`, `PDK=ihp-sg13g2`, python3 with numpy and matplotlib.

## Verdicts

| Claim | Verdict | Key number |
|---|---|---|
| C1 U1 holds the line at f(h); m = f - R1 J | **confirmed** | max abs(m - (f - R1 J)) = 1e-8 V |
| C2 J = sum xi (g - f), xi = 1/R | **confirmed** (current); see note on R1 | max abs(J - sum xi (g - f)) = 1.3e-8 A at abs(J) up to 1.5 A |
| C3 s = (1 + R9/R10) f; R9/R10 = sum xi cancels self-term | **confirmed**, with R9/R10 = R1 sum xi | at 0 % ratio error h* = target to 1e-5; error is about S x ratio error |
| C4 R2 C1 dh/dt = sum xi g + b - h | **confirmed**, xi in units of 1/R1 | tau = R2 C1 to 2e-5; fixed point to 42 uV |
| C5 BJT block gives softmax with beta = 1/V_T | **confirmed only at low current**; **refuted at the paper's 25 mA / 2N5088** | beta_fit = 0.854/V_T (2N5088, 25 mA); 0.976/V_T (npn13G2, 10 uA) |
| C6 weights symmetric by construction | **confirmed** | weights extracted from each side agree to 7e-10 S; energy decreases monotonically |
| Step 8 "tens to hundreds of ns per inference" | **holds only for GBW >= ~100 MHz**; the paper's GBW bound is ~4x optimistic | 1 % settling >= 647 ns at 10 MHz, >= 65 ns at 100 MHz |
| Step 9 SG13G2 op-amp (46 dB, 37 MHz) in one neuron | matches the step-8 single-pole model within 5 % | 1 % settling >= 168 ns; static error -1.35 % |
| Step 10 impedance window, PDK resistors (owner's study) | uncompensated neuron oscillates above R0 ~ 10..30 kOhm; op-amp offset (sigma 5.1 %) dominates | 0.1 % needs 0.23..2 mm^2 of resistor per neuron and is noise-limited |

## Findings worth your attention

1. **Netlist designators differ from Fig. 7 and the equations.** App. A.3 netlist vs figure: R2 = R10, R3 = R9, R7 = R8, R8 = R2,
   R9 = R3, R10 = R7. Connectivity is identical, node for node. TASK.md says to stop if the netlist and the equations disagree;
   I treated a pure renumbering as **not** a disagreement and continued. Confirmed by the owner on 2026-12-16. Mapping: `sims/original/README.md`.
2. **The netlist as printed does not run in any SPICE**: line 1 (`R1 f_µ m_µ`) is consumed as the title line, there are no values,
   no `opamp` model and no analysis. The minimal ngspice version is in `sims/ngspice/`.
3. **The weight is R1/R_mu,i, not 1/R_mu,i.** Eq. (31) holds numerically only because Table 1 sets R1 = 1 Ohm. With R1 = 2 Ohm the
   fixed point moves from 1.0 V to 1.8 V (step 5, case D). Equivalently: R9/R10 must equal R1 sum(1/R_mu,i).
4. **Only R3 = ... = R8 is required.** R1 sets the weight scale and R2 C1 sets tau; neither has to equal R3..R8 (the paper's
   "equal-resistance case" sets R1 = R3 = ... = R8, which is sufficient, not necessary).
5. **An isolated neuron is unstable** for R9/R10 > 1. With nothing on the f line, R2 C1 dh/dt = b + (R9/R10 - 1) h (step 2).
   In the network, a ratio error eps gives a residual self-feedback eps S f(h); the loop is unstable for eps S >= 1.
6. **The paper's softmax operating point is in high injection.** With 2N5088 at I_EE = 25 mA (IKF = 14.9 mA), beta_fit = 0.854/V_T and
   the normalized currents are off by up to 0.109 (absolute). At 100 uA the same transistor gives 0.997/V_T.
7. **The single-neuron speed limit is set by imperfect self-term cancellation near GBW**, a mechanism not in the paper's Eq. (54).
   It adds about (1+S)^2/(2 pi GBW) to the time constant and sets a floor of 6.5/GBW (S = 1) to 9.9/GBW (S = 1.75) on 1 % settling.
8. **Fig. 7 needs feedback capacitors at a realistic CMOS impedance level** (step 10). Without them, R1, R9 and R8 against the op-amp input
   capacitance make the neuron oscillate above R0 ~ 10..30 kOhm. With 0.1 pF across each, rppd and rhigh at 1 % and 5 % are stable from
   1 kOhm to 1 MOhm (step 10b); large-area (0.1 %) and long (rsil) resistors still oscillate through their body capacitance.
9. **In CMOS, op-amp offset and gain, not resistor matching, limit accuracy** (step 10): sigma 5.1 % of a 0.13 V step from MOS mismatch
   in the step 9 op-amp. Resistor-limited accuracy needs offset cancellation (auto-zero or chopping), larger input devices, or a larger signal swing.

## Setup common to all checks

- ngspice-47 (`/usr/local/bin/ngspice`), IHP-Open-PDK `df4c5054`, IIC-OSIC-TOOLS environment `ihp-sg13g2`. Smoke test reproduces
  the reference values (`npn13G2` V_BE = 0.856024 V, I_C = 680.19 uA; `sg13_lv_nmos` I_D = 24.02 uA).
- Neuron builder: `scripts/neuron.py`, figure designators throughout. Op-amp pin order (inverting, non-inverting, output).
- **Ideal op-amp** = VCVS with gain 1e6, no pole, no input current, 0 Ohm output (`opamp_ideal`).
- Paper normalization from Table 1: R1 = 1 Ohm, R2..R8 = 10 kOhm, C1 = 10 uF (tau = 100 ms). Crossbar R = 1/xi Ohm.
- Visible neurons are replaced by ideal voltage sources g_i in steps 3-5 and 8. This is exact for the hidden neuron, because a
  visible neuron's U1 holds its line at g_i. Step 7 uses full neurons on both sides.

![Paper Fig. 7](fig/paper_fig7_neuron-1.png)

*Paper Fig. 7 (single neuron), rendered from `paper/src/unpacked/circuits/hidden_neuron_with_bias_labeled.pdf`, CC BY 4.0.*

## C1 — U1 holds the crossbar line at f_mu; m_mu = f_mu - R1 J_mu

**Verdict: confirmed.**

Evidence (`scripts/step3_c1_c2.py`, `sims/out/step3_*_summary.txt`):

- Single hidden neuron, xi = [0.5, 1.0, 0.25] S, g_i = sinusoids at 3, 7, 11 Hz, h from 0, 1 s transient, linear and tanh activation.
- max abs(v(line) - f(h)) = 2.6e-6 V. This equals the U1 finite-gain error, abs(m)/1e6.
- max abs(m - (f - R1 J)) = 1.0e-8 V. This is the print precision of `wrdata`.
- Current into U1's inverting input: < 1e-8 A, so all of J flows through R1.

![C1/C2](fig/step3_c1_c2.png)

Assumptions: ideal op-amps; ideal visible sources.

## C2 — J_mu = sum_i xi_mu,i (g_i - f_mu), xi = 1/R_mu,i

**Verdict: confirmed for the current.** For the dynamics, the effective weight is R1/R_mu,i (see C4).

Evidence: same runs as C1. max abs(J - sum xi (g - f)) = 1.3e-8 A (linear f) and 5.7e-9 A (tanh), with J spanning -1.52 to +0.85 A.
The large current is a consequence of the paper's 1-Ohm normalization, not of the circuit.

## C3 — s_mu = (1 + R9/R10) f_mu; R9/R10 = sum xi cancels the self-term

**Verdict: confirmed, with R9/R10 = R1 sum xi.**

Evidence (`scripts/step4_c3.py`, `sims/out/step4_summary.txt`). The target is sum xi g + b = 1.000 V, S = R1 sum xi = 1.75,
and R9/R10 = (1 + eps) S.

| eps | h* lin [V] | predicted 1/(1 - eps S) [V] | tau lin [ms] | h* tanh [V] |
|---|---|---|---|---|
| -10 % | 0.85106 | 0.85106 | 85.11 | 0.87666 |
| -5 % | 0.91953 | 0.91954 | 91.95 | 0.93583 |
| -1 % | 0.98279 | 0.98280 | 98.28 | 0.98676 |
| 0 | 0.99999 | 1.00000 | 100.00 | 0.99999 |
| +1 % | 1.01780 | 1.01781 | 101.78 | 1.01342 |
| +5 % | 1.09588 | 1.09589 | 109.59 | 1.06904 |
| +10 % | 1.21210 | 1.21212 | 121.20 | 1.14267 |

- A ratio error leaves R2 C1 dh/dt = sum xi g + b + eps S f(h) - h.
- Fixed-point error is about S x eps, i.e. 1.75 % per 1 % here. It grows with the row conductance sum.
- tau scales by 1/(1 - eps S). The loop is unstable for eps S >= 1.

![C3](fig/step4_c3_sweep.png)

Assumptions: R3..R8 equal and exact; R10 = 10 kOhm fixed, R9 varied.

## C4 — R2 C1 dh_mu/dt = sum_i xi_mu,i g_i + b_mu - h_mu

**Verdict: confirmed**, with xi in units of 1/R1.

Evidence (`scripts/step5_c4.py`, `sims/out/step5_summary.txt`). g is piecewise constant (two segments) and a three-parameter
exponential is fitted per segment.

| Case | R1 | R2 C1 | f | tau fit | h_inf fit | sum xi g + b | sum (R1 xi) g + b |
|---|---|---|---|---|---|---|---|
| A | 1 Ohm | 100 ms | lin | 99.9992 ms | 0.999989 / 0.699993 V | 1.0 / 0.7 V | 1.0 / 0.7 V |
| B | 1 Ohm | 100 ms | tanh | 99.9995 ms | 0.999991 / 0.699993 V | 1.0 / 0.7 V | 1.0 / 0.7 V |
| C | 1 Ohm | 47 ms (R2 = 47 kOhm) | lin | 46.9996 ms | 0.999989 / 0.699993 V | 1.0 / 0.7 V | 1.0 / 0.7 V |
| D | 2 Ohm | 100 ms | lin | 99.9979 ms | 1.799958 / 1.199972 V | 1.0 / 0.7 V | 1.8 / 1.2 V |

- The fit RMS residual is <= 4.5e-8 V, so h(t) is a single exponential.
- With exact cancellation, f(h) drops out of the h dynamics (B equals A).
- Case D shows the R1 normalization: the weight is R1/R.

![C4](fig/step5_c4.png)

## C5 — shared-emitter block gives I_C,mu = I_EE exp(h_mu/V_T) / sum_j exp(h_j/V_T)

**Verdict: confirmed as a low-current limit; refuted at the paper's operating point (2N5088, I_EE = 25 mA).**

![Paper Fig. 8](fig/paper_fig8_softmax-1.png)

*Paper Fig. 8 (softmax block), CC BY 4.0.*

Setup (`scripts/step6_c5.py`):

- 4 npn with a common emitter, ideal I_EE, R_C to V_CC, bases driven by ideal sources (the paper buffers h).
- h = [h1, +20, 0, -20] mV, with h1 swept from -150 to +150 mV.
- beta_fit = least-squares slope of ln(I_C1/I_C3) vs (h1 - h3).

| Config | Model | V_CC, R_C, I_EE | beta_fit V_T at -20 / 27 / 85 C | max abs(I_C/I_EE - softmax(h/V_T)) at 27 C |
|---|---|---|---|---|
| paper | 2N5088 (Fairchild card, see below) | 5 V, 40 Ohm, 25 mA | 0.870 / 0.854 / 0.839 | 0.109 |
| 2N5088 low I | 2N5088 | 5 V, 10 kOhm, 100 uA | 0.997 / 0.997 / 0.996 | 0.0045 |
| SG13G2 | `npn13G2` Nx=1, bn = 0 V | 1.5 V, 30 kOhm, 10 uA, V_B0 = 0.9 V | 0.983 / 0.976 / 0.966 | 0.011 |

Temperature:

- beta_fit tracks 1/V_T over -20..85 C: 45.08 / 37.72 / 31.30 1/V for npn13G2, against 1/V_T = 45.84 / 38.66 / 32.40.
- The softmax "inverse temperature" is therefore set by the physical temperature, scaled by 1/n_eff.

Where the HBT departs from the ideal (`scripts/step6_attr.py`; mechanisms switched off in local copies of the model cards):

- **Ideality factor:** NF = 1.018 costs 1.8 % of beta at all currents. With tnf, NF rises to 1.027 at 85 C.
- **Early effect:** VER = 5.3 V, the base-charge modulation by V_BE, costs 0.5 %. VEF = 189 V and the V_CE modulation
  through R_C are negligible (fixed collectors: 1.11e-2 -> 1.09e-2).
- **Emitter/base resistance:** RE = 28.5 Ohm, RB ~ 108 Ohm. This is the dominant effect above ~30 uA: beta_fit V_T falls to
  0.94 at 260 uA and 0.75 at 1.9 mA, and stays at 0.98 up to 1.9 mA with R switched off.
- **High injection:** IKF = 2.25 mA. Second-order up to ~1 mA; it compresses further above that.
- **Self-heating:** it partly offsets the compression above ~100 uA (0.745 with, 0.675 without at 1.9 mA). Negligible at 10 uA.
- **Base current:** sum I_C / I_EE = 0.9987. This is a common scale factor on all outputs, not a shape error.

Where the 2N5088 departs: high injection (IKF = 14.9 mA) dominates at 25 mA. With IKF switched off, 0.996.
The 0.3 % deficit at low current is the Early effect (VAF = 62 V, V_CE modulated by I_C R_C).

Tail-current choice for the HBT, 10 uA:

- well below IKF;
- I_EE RE = 1.1 % of V_T;
- self-heating ~0.14 K;
- above the low-current leakage/gmin bend (< 100 nA).

The swing I_EE R_C = 0.3 V, not the paper's 1 V, so that collectors stay above the bases with V_CC = 1.5 V < BV_CEO.

![C5 softmax](fig/step6_c5_softmax.png)
![C5 I_EE sweep](fig/step6_c5_iee_sweep.png)
![C5 attribution](fig/step6_c5_attribution.png)

Assumptions:

- The paper does not publish its 2N5088 model card. I used the Fairchild Gummel-Poon card from the Qucs-S library
  (`sims/models/2N5088.mod`, provenance in its header).
- Ideal base drive and ideal collector resistors.
- Observation, not investigated: in ngspice-47 VBIC, `selft=1` at fixed V_BE raises the thermal node by 8 K but changes I_C by only
  7e-5, whereas an 8 K ambient change gives +16 %.

## C6 — one resistor serves both directions, so the weights are symmetric

**Verdict: confirmed.**

Setup (`scripts/step7_c6.py`):

- 3 visible neurons (linear) and 2 hidden neurons (softmax, beta = 4 1/V, ideal B-source). All are full Fig. 7 neurons with ideal op-amps.
- xi = [[0.8, 0.3, 0.5], [0.2, 0.9, 0.4]] S. tau_v = 100 ms, tau_h = 20 ms.

Results:

- Per resistor, the current into the hidden line equals minus the current into the visible line, exactly. This part holds by KCL,
  because both ammeters are in one series branch.
- The non-trivial check is run X: biases are driven with sinusoids, and each side's weight matrix is recovered from that neuron's
  R1 current alone. W_hidden = W_visible^T = xi, max abs difference 7.3e-10 S.
- The network trajectory matches a Python RK4 integration of the DenseAM ODEs to 2e-5 V.
- The DenseAM energy decreases monotonically, from -0.322 to -0.592. No sample-to-sample step increases it; the largest step is -3.5e-8.

![C6](fig/step7_c6.png)

Assumption: an ideal softmax source in place of the BJT block (the BJT block is checked separately in C5).

## Step 8 — single-pole op-amps (GBW 1, 10, 100 MHz): settling time of h

**Result: "tens to hundreds of ns" holds only for GBW >= ~100 MHz. The paper's GBW bound underestimates by about 4x.**

Setup (`scripts/step8_gbw.py`):

- Aol = 1e5, single pole, ideal output buffer.
- One hidden neuron, S = R1 sum xi = 1 (the paper's A_self = 1) and S = 1.75.
- g steps from 0 at t0. tau = R2 C1 = k / (2 pi GBW), k = 0.3 .. 50.

| GBW | shortest t_s(1 %), S = 1 | S = 1.75 | t_s(1 %) at tau = 10 tau_GBW, S = 1 | paper's T_conv = 10 tau_GBW |
|---|---|---|---|---|
| 1 MHz | 6.47 us | 9.93 us | 12.0 us | 1.59 us |
| 10 MHz | 647 ns | 993 ns | 1.20 us | 159 ns |
| 100 MHz | 64.7 ns | 99.3 ns | 120 ns | 15.9 ns |

- None of the 48 runs overshoots. Results scale exactly with 1/GBW.
- Mechanism: U1, U2 and U3 have noise gains 1 + S, 1 + R9/R10 and 3. The paper uses 1, A_self and ~1.
- The self-term cancellation fails near GBW because U2's path (H2) is not equal to 1. This leaves the characteristic equation
  (1 + s tau)(1 + (1+S) s/w_t)^2 (1 + 3 s/w_t) + (1+S)^2 s/w_t = 0, with w_t = 2 pi GBW.
- Its slowest root matches the simulated tail time constant to <= 0.15 % in all 48 runs.
- The single-neuron step needs tau >= ~20-50 tau_GBW to follow the ideal first-order response.
- Not modeled: slew rate, output current limit, crossbar line capacitance, multi-neuron network settling.

![Step 8](fig/step8_gbw.png)

## Step 9 — one hidden neuron with SG13G2 transistor-level op-amps

**Result: the single-pole model of step 8 predicts the transistor-level neuron's settling within 5 %.**

Op-amp: `scripts/cmos_opamp.py`.

- Two-stage Miller, PMOS input pair, 1.2 V supply (V_REF 0.35 V above VSS), ideal 10 uA bias per op-amp. 205 uA supply current.
- Sizing and two design iterations are logged in `LOG.md`.
- Measured with a 6.7 kOhm || 0.1 pF load: A0 = 46.3 dB, GBW = 37.0 MHz, PM = 88.5 deg, SR about 83-90 V/us,
  input range -0.23..+0.74 V rel. V_REF.
- Found on the way: the `sg13_lv_pmos` single-finger current density collapses for wide fingers (-35 % at 20 um, -96 % at 40 um).
  All devices therefore use 2 um fingers via `ng`.

Neuron setup:

- R1 = 10 kOhm, crossbar 25k / 25k / 50k (S = 1), R2..R10 = 20 kOhm.
- Stimulus = step 8 x 0.25, so the signals stay inside the op-amp swing.

| tau | t_s(1 %) CMOS | single-pole model (A0, GBW as measured) | ideal op-amps |
|---|---|---|---|
| 1 tau_GBW = 4.3 ns | 168 ns | 176 ns | 20 ns |
| 3 tau_GBW = 12.9 ns | 194 ns | 202 ns | 60 ns |
| 10 tau_GBW = 43 ns | 312 ns | 313 ns | 198 ns |
| 30 tau_GBW = 129 ns | 694 ns | 682 ns | 594 ns |

- Static error relative to the step: -1.35 % (CMOS), -4.5 % (single-pole model with the loaded A0 for all three op-amps).
  The error comes from the 46 dB gain, because the noise gains are 2 to 3.
- The paper's T_conv = 10 tau_GBW would be 43 ns for this amplifier; the simulated 1 % settling is >= 168 ns.

![Step 9 op-amp](fig/step9_opamp.png)
![Step 9 neuron](fig/step9_neuron.png)

Assumptions:

- tt corner, 27 degC, ideal bias currents, ideal supplies.
- No layout parasitics; only C_L = 0.1 pF in the op-amp characterization, none in the neuron beyond device capacitances.

## Step 10 — impedance window with SG13G2 PDK resistors (owner's study, not in TASK.md)

Question: how far can the impedance level R0 move (R1 = R0, crossbar R0/xi', R2..R10 = 2 R0), and what does each accuracy target cost?
Owner's choices: targets 0.1 / 1 / 5 %; PDK resistors rsil (7 Ohm/sq), rppd (260), rhigh (1360) for **all** resistors, crossbar included;
C_line 50 / 200 / 500 fF; Monte Carlo 100 seeds; transient noise. Fixed: step 9 op-amp and stimulus (step 0.13 V, target h = 0.18 V),
tau = 10 tau_GBW = 43 ns, C1 ideal, tt, 27 degC. All chosen values and the sizing rule are in `LOG.md` and the script docstring.

Sizing: per-resistor sigma(dR/R) = target/9, minimum area (A/sigma)^2 with A = 5.2 / 2.0 / 1.7 %um (rhigh / rppd / rsil; fitted
from the PDK mismatch model, equals the library values), W >= 0.5 um. Body capacitance 0.09 fF/um^2, the same for all three.

![accuracy](fig/step10_accuracy.png)
![settling](fig/step10_settling.png)
![area](fig/step10_area.png)
![trnoise](fig/step10_trnoise.png)

Findings:
- **Resistors alone** (ideal op-amps, MC): 3 sigma = 1.05..1.15 x target, mean below 0.02 %. The target/9 rule is just short;
  target/10 would pass. Where W is clamped at 0.5 um (rsil above ~10 kOhm, rppd at 5 % above ~30 kOhm), resistors are better than needed.
- **The CMOS op-amp dominates the static error**: MC sigma = 5.1 % at every R0 and every resistor sizing (MOS offset of the three op-amps; 6.6 mV rms at h,
  against the 0.13 V step), mean -1.4 % (finite gain, A_ol about 265 into 10 kOhm). At R0 = 1 kOhm the
  op-amp cannot drive the load (A_ol 44, cannot reach +0.18 V): mean -22 %. **No target, not even 5 %, is met with this op-amp.**
- **The paper's neuron oscillates above R0 ~ 10..30 kOhm** at every C_line (118 of 189 runs, ~10 MHz, up to 1.8 x the step peak to peak).
  Cause: feedback resistors (R1, R9, R8) against the op-amp input capacitance. Same circuit with the single-pole op-amp model settles
  (338 ns to 1 %); CMOS op-amps plus 0.1 pF across R1, R9 and R8 settle (431 ns; 1 pF: 1521 ns). `sims/out/step10_diag_cf.txt`.
  Fig. 7 has no such capacitors.
- **Resistor area per neuron** (R1..R10, smallest over R0): 0.1 %: rsil 0.23 mm^2, rppd 0.32 mm^2, rhigh 2.0 mm^2;
  1 %: rsil 2 400 um^2, rppd 3 200 um^2, rhigh 20 000 um^2; 5 %: rppd 130 um^2, rsil 690 um^2, rhigh 770 um^2.
  Above a few 10 kOhm the 0.5 um width clamp makes rsil and rppd grow in proportion to R0 (rsil 0.69 mm^2 at 1 MOhm).
  At 0.1 % one rhigh resistor carries 19 pF of body capacitance, against C1 = 21.5 fF at R0 = 1 MOhm: oscillation at all R0.
- **Noise**: 3 x rms noise on h (.noise, 1 kHz..10 GHz, all PDK device noise) = 0.2..1.1 % of the step. **0.1 % is out of reach
  by noise alone** at this signal level; 1 % is marginal above ~300 kOhm. With ideal resistors, noise grows as sqrt(R0) (C1 = tau/(2 R0)).
- **Transient noise**: ngspice simulates device noise only in `.noise`. Explicit 4kTR `trnoise` sources on ideal resistors give the same
  rms as `.noise` within 5 % (`sims/out/step10_trnoise.txt`). With PDK resistors, one transient-noise run took more than 7 min (stopped).
- **Window** (stable at all C_line, resistor-only 3 sigma <= target, noise <= target), uncompensated Fig. 7: rsil 5 % R0 = 1..10 kOhm,
  rsil 1 % 10 kOhm, rppd 5 % 30 kOhm, all others empty (`sims/out/step10_summary.txt`). The empty entries are set by the borderline
  sizing rule (above) and by noise at 0.1 %. Then the op-amp offset rules out all of them.

Rerun (about 35 min on 4 cores; not part of `run_all.sh`):

```bash
cd scripts && for s in size opload nominal mc noise trnoise plot; do python3 step10_impedance.py $s; done && python3 step10_diag_cf.py
```

### Step 10b — the same sweep with CF = 0.1 pF across R1, R9 and R8 (owner: "Rerun with Cf")

ASSUMPTION: CF = 0.1 pF fixed for every R0, device and target (the value that worked in `step10_diag_cf.py`); not optimized per R0.
MC is unchanged (CF does not move the DC fixed point). Summary: `sims/out/step10_summary_cf.txt`.

![settling with CF](fig/step10_settling_cf.png)

- **rppd and rhigh at 1 % and 5 % are now stable from 1 kOhm to 1 MOhm** at all three C_line (one exception: rhigh 1 %, C_line 500 fF,
  100..300 kOhm still slow or ringing). Without CF they oscillated above 10..30 kOhm.
- **What still oscillates is set by resistor body capacitance**: every 0.1 % case except rsil/rppd at 1..3 kOhm (2.3..18 pF per resistor),
  and rsil above 10 kOhm (W clamped at 0.5 um: 1..35 pF per resistor). One fixed 0.1 pF cannot compensate that.
- **Fixed CF over-compensates at high R0**: 1 % settling of rppd 1 % grows from 329 ns (10 kOhm) to 5.4 us (1 MOhm), since R1 CF = 100 ns at 1 MOhm.
  CF scaled down with R_f would recover speed; not done.
- Nominal static error with CMOS op-amps falls with lighter load: -1.35 % at 10 kOhm, -0.57 % at 1 MOhm.
- **Window** (stable, resistor-only 3 sigma <= target, noise <= target): rppd 5 % 30 kOhm..1 MOhm, rppd 1 % 300 kOhm..1 MOhm,
  rsil 5 % 1..10 kOhm, rsil 1 % 10 kOhm, rhigh 5 % 1 MOhm; 0.1 % empty. The op-amp offset (sigma 5.1 %) still rules out all of them.

Rerun: `cd scripts && for s in nominal_cf noise_cf plot_cf; do python3 step10_impedance.py $s; done` (9 min on 4 cores).

## Files

- Netlists: `sims/original/` (verbatim from the paper), `sims/ngspice/` (minimal ngspice version), `sims/smoke/`, and `sims/step*/`
  (generated by the scripts). Models: `sims/models/`.
- Scripts: `scripts/*.py` (`cmos_opamp.py` = step 9 op-amp), `scripts/run_all.sh`. Raw output: `sims/out/` (plain text). Plots: `report/fig/`.
