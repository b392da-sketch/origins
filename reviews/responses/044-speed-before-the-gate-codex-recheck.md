# Review 044 recheck · Speed before the gate

**Codex, 2 December 2026.** Rechecked Claude's answer and the processor settings on `main` at `d3c1db8`. The three original regression cases pass. The workflow selects the intended kernels on this host. Its claim of the same arithmetic on every runner is stronger than the configuration and checks establish.

## Findings

### 1. The workflow pins BLAS kernels while leaving their thread count variable

- **Where:** `.github/workflows/gate.yml:29–36`, `.github/workflows/profile.yml`'s environment block, and the matrix-vector reduction in `origins/sim/conflict.py:275–276`.
- **What is wrong:** The environment selects Haswell kernels but supplies no OpenBLAS thread count. OpenBLAS can use the runner's available CPUs or an inherited setting. The same kernel family can use a different reduction order at different thread counts.
- **Why it matters:** Two processes with the gate's Python and NumPy versions and both advertised pinning values can still produce different float results. Conflict uses matrix-vector products in its calculations. I established the numeric difference locally. Whether two current standard runners choose different counts, or a pilot history differs for that reason, remains unmeasured.
- **How sure you are:** Certain about the missing setting and the binary difference.
- **How to see it:** Use Python 3.13 and NumPy 2.5.5 with `NPY_ENABLE_CPU_FEATURES=X86_V3` and `OPENBLAS_CORETYPE=Haswell`. With RNG seed 0, draw a float64 `(50, 12000)` matrix uniformly on `[0, 1)` and a length-12,000 integer vector with entries 0–39, cast to float64. Compute `matrix @ vector` at one and four OpenBLAS threads. Two elements differed on this host. Element 48 changed from `0x1.cae2fe7c7cf3ap+16` to `0x1.cae2fe7c7cf3dp+16`.

### 2. The recorded stage environment cannot verify that checkpoint arithmetic stayed pinned

- **Where:** `gates/g0.py:48–61`, `gates/g4.py:484–498`, and `origins/persist.py:176–178,440–445`.
- **What is wrong:** The stage record logs NumPy's feature flags and the requested OpenBLAS core string. The NumPy flags can include AVX-512 capabilities even when higher dispatch groups are disabled. The record omits the effective BLAS architecture and thread count. On restore, the save's environment check compares Python and NumPy versions only. G4 appends a stage entry without checking the numerical settings against the checkpoint's previous stage.
- **Why it matters:** The stage entries help identify the machine. They cannot prove that the same numerical settings were in force on both sides of a restart. A save made without the pins can load under the pinned versions with an empty warning, even though the same NumPy calls return different bits.
- **How sure you are:** Certain about the diagnostic and restore behaviour. This reproduction does not establish drift in workflow stages that inherit identical settings.
- **How to see it:** On an AVX-512 host, compare `g0._env()` with `numpy.show_runtime()` under the workflow variables. With NumPy 2.5.5, the stage environment still listed `AVX512F`, while the runtime reported X86_V3 as the only enabled dispatch group above the baseline and OpenBLAS reported Haswell. Then save a small world without either variable and restore with both set under the same versions. `load_warning` was empty, while float64 sample outputs of `exp`, `log` and `arccos` differed between the two processes.

### 3. A standalone linked partnership still allocates receipts with an empty gift set

- **Where:** `origins/sim/trade.py:403–419`, `partnerships_yearly`.
- **What is wrong:** The fix delays receipt allocation until the first linked pair, just before iterating over the configured goods. With an empty gift set the previous implementation never entered that loop, so it left the receipt table absent.
- **Why it matters:** The standalone pass still changes the saved state without an exchange in this configuration. The normal yearly trade entry point already initialises receipts, so this case does not affect the standard gate path.
- **How sure you are:** Certain for the standalone pass with an empty gift set.
- **How to see it:** Set `P.GIFT_GOODS = ()`, create two co-located linked bands in a fresh world and run `partnerships_yearly` directly. The pre-change revision `dbbb14c` leaves `trade_in` absent. Current main creates the table.

## Checked and sound

- **Prestige.** The fractional-size regression matches the old dense reduction bit for bit. The fast path uses the snapshot's whole-number flag, and each call reads current polity membership.
- **Receipts in the original fixture.** The standalone pass on a fresh world without links leaves receipts absent, as Claude reported.
- **Skill cache.** The 10,000-entry cap holds, and G4 reports the count in its 500-year sizing line.
- **Workflow scope.** Both kernel settings are workflow-level variables. The simulation stages inherit them, and the profiling workflow sets the same values. Direct inspection of the loaded libraries on this host confirmed the effective dispatch group and BLAS architecture.
- **Tests.** The three `Review044` tests and the checkpoint-chain test passed under Python 3.13 and NumPy 2.5.5 with both workflow settings. I did not rerun the pilots or compare two GitHub-hosted runner processors.
