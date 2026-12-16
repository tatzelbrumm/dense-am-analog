# Original netlists from arXiv:2512.15002 (v1)

Source: `paper/src/2512.15002.src` (gzip tar, sha256 `450c5cf694de96785a9cac0a36ba8efb605a0c6241fbe08c070750487b3247ec`),
downloaded 2026-12-16 from https://arxiv.org/src/2512.15002, unpacked into `paper/src/unpacked/`.

The tarball contains exactly one SPICE netlist (search: `grep -n -i "verbatim|lstlisting|.subckt|.model|.tran|.lib" main.tex`).

| File here | Source file | Lines | Context |
|---|---|---|---|
| `single_neuron_appA3.cir` | `paper/src/unpacked/main.tex` | 455-469 (between `\begin{verbatim}` on 454 and `\end{verbatim}` on 470) | Appendix A.3 "SPICE Netlist", single neuron, ideal op-amps, "component values are omitted for brevity", no nonlinearity |

Copied byte-for-byte (`sed -n 455,469p`). It contains non-ASCII characters: `µ` = U+00B5 (UTF-8 `C2 B5`) in node names,
`§` = U+00A7 (UTF-8 `C2 A7`) in `V§b_µ` (LTspice's marker for an instance name that does not start with its prefix letter).

Not in the tarball: component values, the `opamp` subcircuit, any analysis card, the XOR netlist (only a schematic,
`circuits/xor_with_biases_fig.pdf`), and the `2N5088` model card (only named in Appendix C text and the XOR schematic).

## Designators: netlist vs. Fig. 7 / Eqs. (22)-(31)

The netlist and the figure `circuits/hidden_neuron_with_bias_labeled.pdf` (paper Fig. 7) describe the **same topology**,
but six resistor designators are permuted. The equations of Appendix A use the figure's designators.

| Function | Figure / equations | Netlist |
|---|---|---|
| U1 feedback, f_mu -> m_mu | R1 | R1 |
| RC resistor, d_mu -> h_mu | R2 | R8 |
| b_mu -> U3+ | R3 | R9 |
| s_mu -> U3+ | R4 | R4 |
| U3+ -> gnd | R5 | R5 |
| m_mu -> U3- | R6 | R6 |
| U3- -> gnd | R7 | R10 |
| U3 feedback, d_mu -> U3- | R8 | R7 |
| U2 feedback, s_mu -> U2- | R9 | R3 |
| U2- -> gnd | R10 | R2 |

Op-amp pin order in the netlist, deduced from the user-assigned node names `u2-`, `u3-`, `u3+`:
pin 1 = inverting input, pin 2 = non-inverting input, pin 3 = output. With this order, U1 has its - input on f_mu
and its + input on h_mu, as in the figure and in the text ("inserting a nonlinear amplifier between node h_µ and XU1's positive terminal").
