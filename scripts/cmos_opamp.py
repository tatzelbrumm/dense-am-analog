"""SG13G2 two-stage Miller op-amp (sg13_lv_nmos / sg13_lv_pmos, 1.2 V supply) for step 9.

Supply referencing: node 0 is the signal reference V_REF; the rails are global nodes vddo = +0.85 V and vsso = -0.35 V
(i.e. a 1.2 V supply with V_REF 0.35 V above VSS). This lets the neuron builder (which returns R5, R7, R10, C1, sources to node 0)
be used unchanged. Bulks: NMOS -> vsso, PMOS -> vddo.

Topology (pins inm inp out):
  MPB  : PMOS diode, bias. Ideal 10 uA sink from vbp to vsso.            W = 6 u,  L = 0.5 u
  MPT  : PMOS tail, 4 x bias = 40 uA, source vddo, drain tail.           W = 24 u, L = 0.5 u
  MP1  : PMOS input, gate inm, drain x1.   MP2: gate inp, drain x2.      W = 40 u, L = 1 u each (20 uA, gm/Id ~ 15)
  MN3  : NMOS mirror diode at x1.          MN4: mirror output at x2.     W = 4 u,  L = 1 u each
  MN5  : NMOS 2nd stage, gate x2, drain out.                             W = 32 u, L = 1 u (8 x MN4: 160 uA if V_GS matches)
  (iteration 1 used L = 0.5 u, W1 = 20 u, W3 = 2 u, W5 = 16 u: A0 = 43.2 dB, GBW 36.5 MHz; first-stage L raised for gain)
  MP7  : PMOS 2nd-stage load, gate vbp, 15 x bias = 150 uA.              W = 90 u, L = 0.5 u
  Cc, Rz: Miller capacitor 1 pF in series with nulling resistor 1.5 kOhm, x2 -> out.
Polarity: raising inp lowers MP2 current, x2 falls, MN5 current falls, out rises -> inp is non-inverting.
All devices are built from 2 um fingers (ng = W / 2 um): in this PDK version the single-finger current density of
sg13_lv_pmos drops by 35 % at W = 20 um and by 96 % at W = 40 um (step 9 LOG entry), which breaks current mirrors.
Design targets: GBW = gm1/(2 pi Cc) = 0.3 mS/(2 pi 1 pF) ~ 48 MHz; SR = 40 uA / 1 pF = 40 V/us.
"""

VDDO, VSSO = 0.85, -0.35
SIZES = dict(WB=6, WT=24, W1=40, W3=4, W5=32, W7=90, L=0.5, L1=1.0, CC=1e-12, RZ=1.5e3, IB=10e-6)


def opamp_cmos(name="opamp_cmos", s=SIZES):
    L = s["L"]
    return f"""* two-stage Miller op-amp, SG13G2 LV MOS (see scripts/cmos_opamp.py)
.global vddo vsso
.subckt {name} inm inp out
IB vbp vsso {s['IB']:g}
XMPB vbp vbp vddo vddo sg13_lv_pmos w={s['WB']}u l={L}u ng={round(s['WB']/2)}
XMPT tail vbp vddo vddo sg13_lv_pmos w={s['WT']}u l={L}u ng={round(s['WT']/2)}
XMP1 x1 inm tail vddo sg13_lv_pmos w={s['W1']}u l={s['L1']}u ng={round(s['W1']/2)}
XMP2 x2 inp tail vddo sg13_lv_pmos w={s['W1']}u l={s['L1']}u ng={round(s['W1']/2)}
XMN3 x1 x1 vsso vsso sg13_lv_nmos w={s['W3']}u l={s['L1']}u ng={round(s['W3']/2)}
XMN4 x2 x1 vsso vsso sg13_lv_nmos w={s['W3']}u l={s['L1']}u ng={round(s['W3']/2)}
XMN5 out x2 vsso vsso sg13_lv_nmos w={s['W5']}u l={s['L1']}u ng={round(s['W5']/2)}
XMP7 out vbp vddo vddo sg13_lv_pmos w={s['W7']}u l={L}u ng={round(s['W7']/2)}
CC x2 zc {s['CC']:g}
RZ zc out {s['RZ']:g}
.ends {name}
"""


SUPPLY = f".lib cornerMOSlv.lib mos_tt\nVDDO vddo 0 {VDDO}\nVSSO vsso 0 {VSSO}\n"
