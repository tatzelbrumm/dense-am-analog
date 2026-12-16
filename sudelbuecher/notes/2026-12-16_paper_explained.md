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

## Step 10 (running now): the impedance window
- Question: how high may R0 go (low power, small currents) and how low (op-amp drive)? And what does each accuracy
  target cost in resistor area, speed and noise?
- Low end: a 205 µA op-amp can't drive a ~1 kΩ load (A_ol 44, can't reach +0.18 V).
- High end: precision needs area (σ ∝ 1/√(WL)). Area brings body capacitance (0.09 fF/µm²). Large R × large C
  is slow and makes the loops ring. kT/C noise on a small C1 adds to this.
- Op-amp: at 1 % and 0.1 %, its finite gain (−1.35 %) and its MOS offset (≈ ±1.5 % per sample) dominate, not
  the resistors.
