# arXiv:2512.15002, explained in short (for a tired reader)

Written on 2026-12-16 at the owner's request, during the step 10 runs. My own summary of the paper, not a chat log.

## What the machine does
- A **Dense Associative Memory** stores K patterns (here, rows of a resistor crossbar). You give it a noisy or
  partial input. It slides downhill on an energy function and stops on the nearest stored pattern. It's a Hopfield
  network with a sharper non-linearity, so it holds many more patterns than neurons.
- Two layers of "neurons": **visible** (the data, one per pixel or feature) and **hidden** (one per stored pattern).
  Hidden neuron µ measures how well the present visible state matches pattern µ. The visible neurons are then pulled
  toward the patterns whose hidden neurons are strongest.
- The non-linearity f on the hidden layer is what makes it "dense". With f = softmax, only the best-matching pattern
  survives, so recall is very selective.

## How the paper builds it in analog
- **Weights = conductances** of a resistor crossbar. Weight ξ'µi = R1/Rµi, dimensionless.
- **One neuron = an RC integrator plus 3 op-amps** (Fig. 7):
  - U1 is a transimpedance stage. Its − input sits on the crossbar line f_µ, its + input on f(h), so the line is held
    at f(h). The current the crossbar pushes into the line, i.e. the weighted sum, comes out as voltage m via R1.
  - U2 is a non-inverting amplifier, s = (1 + R9/R10)·f. It cancels the self-loading of the line by its own
    resistors. That only works if **R9/R10 = R1·Σ 1/Rµi** (= S).
  - U3 is a summer, d = b + s − m (bias + correction − weighted sum).
  - R2·C1 is the leaky integrator. h relaxes toward d with time constant τ. The fixed point is h = weighted sum + bias.
- **Softmax** on the hidden layer: BJT differential pairs (exp of V_BE), with currents normalized by a shared tail.
  β = 1/V_T is set by temperature.
- Visible and hidden layers are coupled through the **same** crossbar, read in both directions. That gives the
  symmetric weights (C6) that guarantee an energy function, so the network always settles and never oscillates
  (ideal case).
- The headline claim: convergence in ~10 τ_GBW of the op-amps, i.e. ns-scale recall, and the speed doesn't grow
  with network size.

## What our steps found (one line each)
- C1/C2 (fixed point, dynamics): correct with ideal op-amps.
- C3: the fixed point depends on the **ratio** R9/R10 matching S. A ratio error ε gives a fixed-point error ≈ S·ε,
  and the neuron goes unstable for εS ≥ 1. Ratio matching is the critical spec.
- C4: τ fits R2·C1.
- C5: BJT softmax works. With 2N5088 at 25 mA, high injection pushes β_fit·V_T to 0.85. npn13G2 at 10 µA
  gives 0.98.
- C6: symmetric network, converges.
- Step 8: with finite-GBW op-amps, settling to 1 % takes ≈ 6.5–10 / GBW, about 4× slower than "10 τ_GBW" taken
  literally.
- Step 9: with a real SG13G2 op-amp (A0 46 dB loaded, 37 MHz), the neuron works. Static error −1.35 % from the
  finite op-amp gain.

## Step 10 (done): the impedance window, SG13G2 PDK resistors
- Low end: the 205 µA op-amp can't drive ~1 kΩ (A_ol 44, can't reach +0.18 V): −22 % error at R0 = 1 kΩ.
- High end: Fig. 7 **oscillates above R0 ≈ 10–30 kΩ** (~10 MHz). Cause: the feedback resistors R1, R9 and R8 against the op-amp
  input capacitance. 0.1 pF across each restores settling.
- Resistors alone meet their target (3σ ≈ 1.05–1.15 × target with σ = target/9 per resistor). The cost is area: 0.1 % needs
  0.23–2 mm² of resistor per neuron.
- **The op-amp dominates**: MOS offset gives σ = 5.1 % of the step, finite gain −1.4 %. Not even 5 % is met without offset
  cancellation.
- Noise: 3σ = 0.2–1.1 % of a 0.13 V step, so 0.1 % is noise-limited.
- Step 10b, with 0.1 pF across R1, R9 and R8: rppd and rhigh at 1 % and 5 % are stable from 1 kΩ to 1 MΩ. 0.1 % and long rsil
  resistors still oscillate through their own body capacitance. The fixed 0.1 pF slows things at high R0 (5.4 µs to 1 % at 1 MΩ).
