for s in $(seq 1 200); do cat > m.cir <<X
mc
.lib cornerRES.lib res_typ_mismatch
.options seed=$s
V1 a 0 0.1
XR1 a 0 0 rhigh w=2u l=20u mm_ok=1
XR2 a 0 0 rppd w=2u l=20u mm_ok=1
XR3 a 0 0 rsil w=2u l=20u mm_ok=1
.control
op
echo RES \$&@n.xr1.nr1[r_dc] \$&@n.xr2.nr1[r_dc] \$&@n.xr3.nr1[r_dc]
.endc
.end
X
ngspice -b m.cir 2>&1 | grep ^RES; done
