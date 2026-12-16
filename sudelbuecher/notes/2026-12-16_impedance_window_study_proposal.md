# Proposal (not run): impedance-window study for an on-chip DenseAM neuron

Written by the assistant; not verbatim. Status: **proposed, waiting for the owner's choices.** Nothing below has been simulated.

## Question

For one hidden neuron (Fig. 7) in SG13G2 at 1.2 V: over which impedance level R0 does the neuron still meet an accuracy
target at a given op-amp GBW and power? Low R0 costs op-amp gain and current; high R0 costs bandwidth (line capacitance),
noise (smaller C1 at fixed tau) and area.

## Fixed by me unless the owner changes it

| Item | Value | Why |
|---|---|---|
| Scaling | R1 = R0, crossbar R = R0/xi', R2..R10 = 2 R0, R9 = S * R10 | keeps all ratios of step 9 |
| Crossbar | xi' = [0.4, 0.4, 0.2], S = 1 | same as steps 8 and 9 |
| R0 sweep | 1k, 3k, 10k, 30k, 100k, 300k, 1M Ohm | 3 decades around step 9's 10 kOhm |
| tau | 10 tau_GBW | the paper's T_conv argument uses tau ~ tau_GBW; 10x is where step 8 shows near-ideal settling begins |
| Op-amp | step 9 two-stage Miller, same bias (205 uA) | measures what load does to A0 at fixed power |
| Stimulus | step 9 (g 0 -> [0.15, 0.075, 0.2] V, b = 0.05 V) | stays in the op-amp swing |
| Corner / temperature | tt, 27 degC | first pass only |

## Needs the owner's choice (no default assumed)

1. **Accuracy target** for the fixed point and for settling (e.g. 1 % of the step? 0.1 %?).
2. **Resistor device** for R1..R10: SG13G2 `rhigh`, `rppd`, or `rsil` (different sheet resistance, TC, mismatch, parasitic C).
3. **Crossbar device:** same PDK poly resistor, or an ideal resistor standing for a programmable element (RRAM etc.)?
4. **Crossbar line capacitance** per line: values to sweep (no layout exists); my suggestion 50 / 200 / 500 fF.
5. **Mismatch:** PDK mismatch Monte Carlo (`resistors_mod_mismatch.lib`, `mos_tt_mismatch`), how many runs (e.g. 100)?
6. **Noise:** `.noise` (small signal, integrated on h) or transient noise?

## Metrics per R0

- fixed-point error of h vs sum xi' g + b (nominal and Monte Carlo spread)
- 1 % settling time; stability of the U1 loop with C_line (phase margin from a loop-gain probe)
- integrated noise on h, rms, vs swing
- op-amp A0 under its actual load
- total resistor area estimate from the chosen device's sheet resistance
