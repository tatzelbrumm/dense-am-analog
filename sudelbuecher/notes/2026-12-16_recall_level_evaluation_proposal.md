# Proposal (not run): judge the non-idealities at the level of recall, not fixed-point accuracy

Written 2026-12-16 after the owner's decision: no offset cancellation that breaks continuous-time operation (no auto-zero
phase, no chopping) for now. The step 10 results ("exhaustive test of the existing circuit") are the basis. Proposal only.

## Why the step 10 pass/fail criterion is the wrong yardstick
Step 10 asked whether each neuron's fixed point h* is within 0.1 / 1 / 5 % of a 0.13 V step. That is a standard
analog-accuracy criterion. A Dense Associative Memory computes something else: which stored pattern the state falls into.
What matters is whether an error changes the **attractor**, not whether h* is exact. Consequences (my reading of the paper's
model; to be checked by simulation):

1. **Softmax is shift-invariant.** softmax(h + c) = softmax(h) for a constant c common to all hidden neurons. A systematic
   error common to all hidden neurons (same op-amp, same layout, same finite-gain error) cancels in the hidden layer.
   Only the neuron-to-neuron spread acts.
2. **A common gain error rescales β.** If every h_µ is scaled by (1 − g), the softmax sees β(1 − g): a 1.4 % gain error is a
   1.4 % change of "temperature". That is comparable to a 4 K change at 300 K. It doesn't change which pattern wins.
3. **Random offsets act as extra per-neuron biases b_µ.** The step 10 MC σ of 5.1 % of 0.13 V is 6.6 mV at h. In logit
   units β·σ = 6.6 mV / 25.85 mV ≈ 0.26 (β = 1/V_T at 27 °C, assuming h drives the softmax directly as in C5). The
   recall flips only if this spread is comparable to the logit gap β·(h_best − h_second). The gap depends on the
   stored patterns and the query, not on the circuit.
4. **Symmetry (C6) does not depend on offsets.** Offsets add biases, not asymmetric weights, so the energy function still
   exists and convergence is preserved. Resistor mismatch in the crossbar doesn't break symmetry either: one resistor
   serves both directions.

## Proposed step 11: recall error rate vs non-idealities
- Network: N visible, K hidden (e.g. N = 16..64, K = 4..16 random ±1 patterns; to be chosen), softmax hidden layer,
  the paper's equations.
- Non-idealities drawn from the step 10 data, per neuron and per MC seed: fixed-point offset (σ from step10_mc.txt), common
  gain error (mean from step10_mc.txt), resistor mismatch of the crossbar (σ from step10_geometry.txt per device and target).
- Measure: fraction of queries (stored pattern with p % bits flipped) that recall the correct pattern; compare with the ideal
  network for the same queries. Sweep β, p, K/N and the non-ideality scale.
- Two possible levels, to be chosen by the owner:
  a) numpy model of the paper's ODEs with the non-idealities as parameters (fast; thousands of queries);
  b) ngspice behavioral network (step 7 style) with offsets as explicit sources (slower; tens of queries), as a spot check of (a).
- Result: the impedance window re-judged by "recall unaffected" instead of "h* within x %". It's likely much wider than
  the step 10 window, but that is a hypothesis.

## Open choices for the owner
1. Network size and pattern statistics (N, K, random ±1 or a dataset).
2. Level (a), (b) or both.
3. β: fixed at 1/V_T (BJT softmax as in C5), or swept.
