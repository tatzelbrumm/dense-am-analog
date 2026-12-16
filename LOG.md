# LOG

Running log of the task in `TASK.md`. One entry per step. All times are session dates (2026-12-16).

## 2026-12-16 — Step 0: environment check

Commands (run from repo root unless stated):

```
grep -E "_OK|_FAILED|SETUP_DONE|DANGLING" /foss/setup.log
echo $PDK_ROOT $PDK
command -v ngspice
ngspice --version
git -C /foss/pdks/IHP-Open-PDK rev-parse HEAD
ls /foss/pdks/ihp-sg13g2/libs.tech/ngspice/osdi/
cp /foss/pdks/ihp-sg13g2/libs.tech/ngspice/.spiceinit sims/smoke/
cd sims/smoke && ngspice -b npn13G2_op.cir && ngspice -b nmos_op.cir
```

Results:

- `/foss/setup.log`: `TOOLS_OK`, `PIP_OK`, `PDK_OK`, `PDK_DANGLING_LINKS libs.tech 0`, `PDK_DANGLING_LINKS libs.ref 0`,
  `APT_OK`, `OSDI_COMPILED_OK 27s`, `CACE_OK`, `SETUP_DONE ihp-sg13g2 35s`. No `_FAILED`. -> pass.
- `PDK_ROOT PDK` = `/foss/pdks ihp-sg13g2` -> pass.
- ngspice: `/usr/local/bin/ngspice`, `ngspice-47`, creation date Fri Oct 30 17:16:00 UTC 2026, compiled with KLU.
- IHP-Open-PDK HEAD: `df4c5054ee8ca481c3eb873687274f28cdb50b1e` -> matches expected.
- OSDI directory: `cap_cmomf.osdi cap_cmomi.osdi mosvar.osdi psp103.osdi psp103_nqs.osdi r3_cmc.osdi`.
- Python: 3.13.18 at `/usr/local/bin/python3`, numpy 2.5.3, matplotlib 3.11.2. scipy not installed (not needed; fits use numpy).
- Smoke test (27 degC, `hbt_typ`, `mos_tt`):

| Device | Bias | Quantity | Simulated | Reference | Match |
|---|---|---|---|---|---|
| `npn13G2` Nx=1 | I_B = 1 uA, V_CE = 1.2 V, bn = 0 | V_BE | 0.856024 V | 0.856 V | yes |
| | | I_C | 680.19 uA | 680 uA | yes |
| `sg13_lv_nmos` W=1u L=0.13u ng=1 | V_GS = 0.6 V, V_DS = 1.2 V, bulk = 0 | I_D | 24.02 uA | 24 uA | yes |

Raw output: `sims/out/smoke_npn13G2.txt`, `sims/out/smoke_nmos.txt`.

Assumptions:

- `.spiceinit` is copied into every simulation directory (it loads the OSDI files and sets `sourcepath`, so `.lib cornerHBT.lib` resolves).
- Smoke test npn: `XQ1 c b 0 0 npn13G2 Nx=1`, i.e. emitter and `bn` both at node 0. Base driven by an ideal 1 uA current source.
- Smoke test nmos: source and bulk at node 0.
