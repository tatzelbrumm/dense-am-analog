"""Netlist builders for the DenseAM neuron of arXiv:2512.15002, Fig. 7 (App. A).

Designators follow the FIGURE and the equations (not the App. A.3 netlist; see sims/original/README.md).
Every element name carries the neuron tag T, e.g. R9_h1. Node names:
  h_T    capacitor node (state h_mu)            a_T   f(h_T), output of the activation block = U1+ input
  L      the neuron's crossbar line (f_mu line) m_T   U1 output     s_T  U2 output     d_T  U3 output
  u2m_T  U2-     u3p_T  U3+     u3m_T  U3-     bs_T  bias source + terminal
Ammeters (0 V sources), current positive in the direction stated:
  VR1_T   : f line -> R1 -> m_T   (this is J_mu as defined in the paper: from f_mu to m_mu through R1)
  Vx_<line>_<other> : from the crossbar resistor into the line <line>
Op-amp pin order everywhere: (inverting, non-inverting, output).
"""

OPAMP_IDEAL = """* ideal op-amp: VCVS, gain 1e6, no pole, infinite input impedance, 0 Ohm output
.subckt opamp_ideal inm inp out
E1 out 0 inp inm 1e6
.ends opamp_ideal
"""

OPAMP_SP = """* single-pole op-amp: gm = Aol into 1 Ohm || Cp (pole fp = GBW/Aol), then ideal unity buffer (0 Ohm output)
.subckt opamp_sp inm inp out Aol=1e5 GBW=10Meg
G1 0 x inp inm {Aol}
Rp x 0 1
Cp x 0 {Aol/(6.283185307179586*GBW)}
E1 out 0 x 0 1
.ends opamp_sp
"""


def act_line(tag, f):
    """Activation block between h_T and a_T. f: 'lin' (wire, as in the paper's netlist) or a B-source expression in which
    '{h}' stands for this neuron's own state voltage v(h_T); other neurons' nodes may be named directly (e.g. softmax)."""
    if f == "lin":
        return f"Vact_{tag} a_{tag} h_{tag} 0\n"          # 0 V source = wire (keeps node a_T)
    return f"Bact_{tag} a_{tag} 0 V = {f.replace('{h}', f'v(h_{tag})')}\n"


def neuron(tag, line, k, b, R1=1.0, Rn=10e3, C1=10e-6, f="lin", opamp="opamp_ideal", R9=None, oparams=""):
    """One neuron of Fig. 7. k = R9/R10 (R10 = Rn, R9 = k*Rn unless R9 given). R2..R8 = Rn. b = bias voltage."""
    R10 = Rn
    R9 = k * Rn if R9 is None else R9
    t = tag
    s = f"* ---- neuron {t}: R1={R1:g} R2..R8={Rn:g} R9={R9:g} R10={R10:g} (R9/R10={R9/R10:g}) C1={C1:g} b={b:g} f={f}\n"
    s += act_line(t, f)
    s += f"XU1_{t} {line} a_{t} m_{t} {opamp} {oparams}\n"
    s += f"VR1_{t} {line} r1_{t} 0\nR1_{t} r1_{t} m_{t} {R1:g}\n"
    s += f"XU2_{t} u2m_{t} {line} s_{t} {opamp} {oparams}\n"
    s += f"R9_{t} s_{t} u2m_{t} {R9:.10g}\nR10_{t} u2m_{t} 0 {R10:g}\n"
    s += f"Vb_{t} bs_{t} 0 {b:g}\nR3_{t} bs_{t} u3p_{t} {Rn:g}\nR4_{t} s_{t} u3p_{t} {Rn:g}\nR5_{t} u3p_{t} 0 {Rn:g}\n"
    s += f"XU3_{t} u3m_{t} u3p_{t} d_{t} {opamp} {oparams}\n"
    s += f"R6_{t} m_{t} u3m_{t} {Rn:g}\nR7_{t} u3m_{t} 0 {Rn:g}\nR8_{t} d_{t} u3m_{t} {Rn:g}\n"
    s += f"R2_{t} d_{t} h_{t} {Rn:g}\nC1_{t} h_{t} 0 {C1:g}\n"
    return s


def xres(line_a, line_b, R, tag):
    """Crossbar resistor between lines line_a and line_b, with one ammeter at EACH end.
    i(Vx_<line_a>_<tag>) = current into line_a from this resistor; i(Vx_<line_b>_<tag>) = current into line_b."""
    return (f"Vx_{line_a}_{tag} xa_{tag} {line_a} 0\n"
            f"Rx_{tag} xa_{tag} xb_{tag} {R:.10g}\n"
            f"Vx_{line_b}_{tag} xb_{tag} {line_b} 0\n")
