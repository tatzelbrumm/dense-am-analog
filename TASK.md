# TASK: Verify the analog Dense Associative Memory neuron circuit by simulation

## Source

- Paper: M. G. Bacvanski, X. You, J. Hopfield, D. Krotov,
  "Dense Associative Memories with Analog Circuits", arXiv:2512.15002 (v1, 17 Dec 2025), CC BY 4.0.
- Abstract: https://arxiv.org/abs/2512.15002
- PDF: https://arxiv.org/pdf/2512.15002
- TeX source (tarball, contains the appendices): https://arxiv.org/src/2512.15002
- Shown on a slide in Dmitry Krotov's Rockwood Memorial Lecture 2026.

## Why

A first reading of the hidden-neuron schematic (Appendix A, Fig. 7) gave the claims below.
This task checks each claim by simulation, not by argument.

Claims to check (numbering is used in the report):

- C1. U1 holds the crossbar line at f_mu = f(h_mu), and the crossbar current J_mu
  flows through R1, so that m_mu = f_mu - R1 * J_mu.
- C2. The crossbar current is J_mu = sum_i xi_mu_i * (g_i - f_mu), with xi_mu_i = 1 / R_mu_i.
- C3. U2 gives s_mu = (1 + R9/R10) * f_mu, and R9/R10 = sum_i xi_mu_i cancels the self-term -f_mu * sum_i xi_mu_i.
- C4. Net result: R2 * C1 * dh_mu/dt = sum_i xi_mu_i * g_i + b_mu - h_mu.
- C5. The shared-emitter BJT block gives collector currents
  I_C_mu = I_EE * exp(h_mu / V_T) / sum_j exp(h_j / V_T), i.e. a softmax with beta = 1 / V_T.
- C6. Because one physical resistor serves both directions, the hidden layer sees xi and the visible layer
  sees xi transpose, so the weights are symmetric by construction.

## Environment and process

- The session runs in the cloud environment `ihp-sg13g2`, whose setup script is `setup-ihp-sg13g2.sh` from
  https://github.com/tatzelbrumm/claude-cloud-config (branch `add-ihp-sg13g2`, commits `e87c400` and `ff62b12`):
  IIC-OSIC-TOOLS 2026.10 tools under `/foss/tools`, PDK under `/foss/pdks/ihp-sg13g2`,
  environment variables `PDK_ROOT=/foss/pdks`, `PDK=ihp-sg13g2`. Read that repo's `README.md` if anything is unclear.
- Process for every PDK device in this task: **IHP SG13G2** (full BiCMOS), because the softmax block needs npn
  transistors with separate collectors, which sg13cmos5l does not have.
- The HBTs (`npn13G2`, `npn13G2l`, ...) are VBIC (level 9), built into ngspice, in `cornerHBT.lib`. The MOSFET and
  resistor models use OSDI files, which the setup script compiles into `/foss/pdks/ihp-sg13g2/libs.tech/ngspice/osdi/`.
- Ideal R, C and op-amps stay ideal unless a step says otherwise. PDK devices are used where a step names them.

## Steps

Do the steps in order. After each step: commit, push, and append one entry to `LOG.md`
(what you ran, exact command lines, what came out, what you assumed).

0. Check the environment. Check, do not assume:
   - `grep -E "_OK|_FAILED|SETUP_DONE|DANGLING" /foss/setup.log` shows `SETUP_DONE ihp-sg13g2` and `OSDI_COMPILED_OK`
     (or `OSDI_OK`). If not, stop and report.
   - `echo $PDK_ROOT $PDK` prints `/foss/pdks ihp-sg13g2`. If not, stop and report.
   - `command -v ngspice` and `ngspice --version` (expected: ngspice-47). Record the paths.
   - Record `git -C /foss/pdks/IHP-Open-PDK rev-parse HEAD` (expected: `df4c5054ee8ca481c3eb873687274f28cdb50b1e`)
     and `ls /foss/pdks/ihp-sg13g2/libs.tech/ngspice/osdi/`.
   - For every simulation directory, copy `/foss/pdks/ihp-sg13g2/libs.tech/ngspice/.spiceinit` into it.
   - Smoke test: operating point of one `npn13G2` and one `sg13_lv_nmos`. Put both netlists in `sims/smoke/`.
     Reference values from the environment's test run (ngspice-47, 27 degC): `npn13G2` with I_B = 1 uA at V_CE = 1.2 V
     gives V_BE = 0.856 V, I_C = 680 uA; `sg13_lv_nmos` W = 1 um, L = 0.13 um, V_GS = 0.6 V, V_DS = 1.2 V gives I_D = 24 uA.
1. Download the TeX source from https://arxiv.org/src/2512.15002 into `paper/src/`.
   Unpack it. Find every SPICE netlist in it (the HTML version mentions one in Appendix A.3).
   Copy each netlist verbatim into `sims/original/`, and record file name and line numbers of where it came from.
   If no netlist exists, say so in `LOG.md` and build one from the schematic and Eqs. (26)-(28), listing every value you chose.
2. Run each original netlist in ngspice as-is. Record the ngspice version (`ngspice --version`).
   If the syntax is not ngspice-compatible (for example LTspice-only syntax), make the smallest change that works,
   put the changed copy in `sims/ngspice/`, and list every change line by line in `LOG.md`.
3. Check C1 and C2: probe the crossbar node, m_mu and the crossbar current. Compare simulated m_mu with f_mu - R1 * J_mu.
4. Check C3: sweep R9/R10 by -10 %, -5 %, -1 %, 0, +1 %, +5 %, +10 % around sum_i xi_mu_i.
   Report how the fixed point of h_mu moves.
5. Check C4: from a transient, fit the time constant of h_mu and compare it with R2 * C1.
   Compare the settled h_mu with sum_i xi_mu_i * g_i + b_mu.
6. Check C5: simulate the BJT block alone, twice:
   a. with the paper's own transistor model (whatever its netlist uses),
   b. with SG13G2 `npn13G2` HBTs (`.lib cornerHBT.lib hbt_typ`; the subcircuit has 4 pins `c b e bn`, tie `bn` to the lowest supply).
      Choose the tail current inside the HBT's useful current range and log why.
   For both: compare collector currents with the softmax formula at 27 degC, then sweep temperature
   (-20, 27, 85 degC) and report the fitted beta against 1 / V_T. Report where the HBT version departs from the ideal
   (high injection, base current, Early effect, emitter/base resistance).
7. Check C6: in a network with at least 2 visible and 2 hidden neurons, show the same resistor current
   appears with opposite sign in the visible and hidden neuron of its pair.
8. Optional, only if steps 1-7 are done: replace ideal op-amps by a single-pole model
   (GBW 1 MHz, 10 MHz, 100 MHz) and report settling time of h_mu. The paper claims tens to hundreds of ns per inference.
9. Optional, only if step 8 is done: one hidden neuron with U1-U3 as a simple SG13G2 transistor-level op-amp
   (`sg13_lv_nmos` / `sg13_lv_pmos`, 1.2 V). Log every sizing choice. Compare with step 8.

## Deliverables

- `report/REPORT.md`: one section per claim C1-C6 (and step 8 if done), each with: verdict
  (confirmed / refuted / could not test), the evidence (numbers and a plot), and every assumption made.
- Plots as PNG in `report/fig/`.
- Raw simulation output as plain text files in `sims/out/`.
- All netlists and scripts needed to rerun everything, plus one command in `report/REPORT.md` that reruns it all.

## Out of scope

- sg13cmos5l, sky130A, gf180mcuD. (sky130A may be a later task, once `setup-sky130A.sh` of claude-cloud-config is tested.)
- Layout of any kind.
- No changes to anything outside this repository, including `/foss`.

## When to stop and ask

- The paper's netlist and the paper's equations disagree.
- A step needs a network host that is blocked.
- A step would take more than about 30 minutes of simulation time.
