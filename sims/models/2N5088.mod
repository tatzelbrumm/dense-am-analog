* 2N5088 Gummel-Poon model (Fairchild, "Si npn Fairchild TO92").
* Provenance: Qucs-S component library, library/Transistors.lib, component "2N5088" (model Q2N5088_),
*   https://raw.githubusercontent.com/ra3xdh/qucs_s/master/library/Transistors.lib (fetched 2026-12-16, line 422);
*   identical in Qucs/qucs master and develop branches.
* Converted from the Qucs _BJT property list to SPICE syntax, value for value. Not converted (left at SPICE default):
*   Qucs Rbm=0 with Irb=0 (SPICE: IRB=inf -> RBM unused), Ikr=0 and Var=0 and Isc=0 (SPICE: 0 = infinite / off),
*   Cjs=0, Kf=0, Ptf=0, Tnom=26.85 degC (SPICE default TNOM = 27 degC used; 0.15 K difference).
* The paper (arXiv:2512.15002 App. C) names 2N5088 but does not publish the model card it used. ASSUMPTION: this one.
.model Q2N5088 NPN(IS=5.911f NF=1 NR=1 IKF=14.92m VAF=62.37 ISE=5.911f NE=1.394 NC=2 BF=1122 BR=1.271
+ RB=10 RC=1.61 RE=0 CJE=4.973p VJE=0.75 MJE=0.4146 CJC=4.017p VJC=0.75 MJC=0.3174 XCJC=1 FC=0.5
+ TF=821.7p XTF=7 VTF=4 ITF=0.35 TR=4.673n XTB=1.5 XTI=3 EG=1.11)
