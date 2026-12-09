# ALP-ttbar Toy MC v3.7 — Pre-Registration

**Fine Loss-Budget Scan Between 3% and 5% and Held-Out Threshold Calibration of the Two-Stage Discriminator**

- DOI: [10.5281/zenodo.24975644](https://doi.org/10.5281/zenodo.24975644)
- Predecessor: v3.6 post-registration, [10.5281/zenodo.24964324](https://doi.org/10.5281/zenodo.24964324)
- Date: 2026-12-09
- Author: W. S. Paik (Independent Researcher, Auckland, New Zealand)

A toy Monte Carlo study (displaced ALP → e⁺e⁻ in tt̄), not a detector simulation.

## Why v3.7

v3.6 (verdict SUPPORTED) found that a λ_pos pre-selection at a 3% stage-1 loss budget (ε* = 0.97) sends about 11% of the conversion candidates to the full fit with a mean change of the toy UL proxy of +0.010%, while 5% costs +1.36%; the in-band share of the lost signal was 75.4% at 3% and 40.3% at 5%. No budget in between was measured, and the stage-1 threshold was set on the same sample on which it was evaluated.

- **Fine scan:** ε* ∈ {0.98, 0.97, 0.965, 0.96, 0.955, 0.95}, in-sample threshold, the v3.6 code path imported unchanged.
- **Held-out threshold:** for every evaluation seed i, the stage-1 threshold t1 is set on the signal of calibration seed j = i + 50 and applied unchanged to seed i, at ε* ∈ {0.97, 0.965, 0.96, 0.955, 0.95}; the achieved signal fraction is recorded. Only t1 is fixed on the calibration seed: the stage-2 threshold and mass window, and the threshold and mass window of the full-tag reference, are each optimised on the evaluation seed, as in v3.6.
- **New seeds:** evaluation i = 150–199, calibration j = 200–249 (not used in v3.0–v3.6). Arms T, M, M0; x ∈ {0, 25, 50, 100, 200, 400}; v3.4 grid.

## No pilot

Seeds 150–249 have not been run. The only pre-freeze run of the full v3.7 code path is the smoke test on unregistered seeds 0 and 1 (PASS/FAIL only). Predictions rest on the published v3.6 per-seed results (seeds 100–149) and on an analytic calculation with the frozen tag formula that generates no toy sample (`analytic_expectations_v37.py`).

## Gates and predictions

ρ = UL_2s/UL_full; superscript ho = held-out threshold. Arm M, x = 0, means over seeds 150–199 unless stated.

| ID | Tier | Criterion |
|---|---|---|
| G0 | Gate | On seeds 100–149, reproduces the published v3.6 rows (full tag, λ_pos, in-sample two-stage and lost-signal location at 0.98/0.97/0.95): relative 1e-9 for values; thresholds t_full, t_pos, stage-1 t1 and stage-2 t2s exactly identical; NaN, missing or finite/non-finite mismatches fail. If G0 fails the run stops (exit code 2, details in `v37_g0_failure.json`) before any seed 150–249 is run |
| G1 | Gate | In-sample ε1 ≥ ε*; in-sample f_fit non-increasing; window-tracking scan equals the published scan; 0 ≤ ℓ ≤ 1 and UL_2s ≤ UL_full/(1 − ℓ) for both thresholds; every held-out threshold is a λ_pos value of the calibration seed; evaluation, calibration and published seeds disjoint |
| G2 | Gate | ≤ 5% of seeds (≤ 2 of 50) with the two-stage optimum at λ = 100 and B > 0, for every arm, x, ε* and threshold mode |
| C1 | Core | ρ(0.97) < ρ(0.965) < ρ(0.96) < ρ(0.955) < ρ(0.95) |
| C2 | Core | ρ(0.965) < 1.005 |
| C3 | Core | ρ^ho(0.97) < 1.01 |
| C4 | Core | ε1^ho(0.97) ≥ 0.965 (one-sided: mean achieved signal retention of at least 96.5%; two-sided deviations are D2) |
| S1 | Secondary | pooled in-band share of lost signal falls strictly from 0.97 to 0.95 |
| S2 | Secondary | pooled in-band share of lost signal > 0.5 at ε* = 0.96 |
| S3 | Secondary | pooled in-band share of lost signal < 0.5 at ε* = 0.95 (v3.6 S4 refutation replicates) |
| S4 | Secondary | ρ(0.95) > 1.01 (replication) |
| S5 | Secondary | f_fit^ho(0.97) < 0.30 |
| S6 | Secondary | \|mean (UL_2s^ho − UL_2s)/UL_full\| < 0.002 at ε* = 0.97 |
| D1 | Diagnostic | ρ(0.96, x = 400) < ρ(0.96, x = 0) |
| D2 | Diagnostic | max over ε* of \|ε1^ho − ε*\| < 0.005 |

A value equal to a margin counts as REFUTED, except C4 (≥). Overall verdict, in order:

- NOT EVALUATED if G0 or G1 fails.
- INDETERMINATE if G2 fails, or if any of C1–C4 is not evaluable.
- SUPPORTED if C1–C4 are all confirmed.
- NOT SUPPORTED if C2 and C3 are both refuted.
- PARTIAL otherwise.

## Pre-freeze checks

- **G0 (closure mode, seeds 100–149):** 900 rows, 0 mismatches. Only published v3.6 quantities computed; seeds 150–249 not touched.
- **Smoke test (unregistered seeds 0 and 1):** PASS. Runs the full code path; only PASS/FAIL printed, no value written, read or used.
- **Decision-logic tests:** 83/83 passed.

## Files

| File | Content |
|---|---|
| `ALP-ttbar_Toy-MC_v3.7_Pre-Registration_..._2026-12-09.pdf` | Pre-registration document |
| `run_v37_prereg.py` | Registered runner (`--closure`, `--smoke`, full run) |
| `analytic_expectations_v37.py`, `.json`, `_output.txt` | Analytic expectation (no toy sample) |
| `logic_tests_v37.py`, `logic_tests_v37_output.txt` | Decision-logic tests |
| `v37_prefreeze_closure.json`, `closure_run.log`, `smoke_run.log` | Pre-freeze G0 run and smoke test |
| `generate_v37_prereg.py` | PDF generator |
| `run_v36_prereg.py`, `v36_prereg_per_seed.csv`, `analytic_expectations_v36.py`, `.json` | Published v3.6 runner, results and analytic calculation (unchanged, MD5-verified) |
| `run_v35_prereg.py`, `v35_prereg_per_seed.csv`, `analytic_expectations_v35.py`, `.json` | Published v3.5 runner, results and analytic calculation (unchanged) |
| `run_v34_prereg.py`, `run_v33_prereg.py`, `fitterm_v33.py`, `run_v32_prereg.py`, `pileup_v32.py`, `v34_prereg_per_seed.csv`, `v32_prereg_per_seed.csv` | Unchanged earlier modules and reference data |
| `frozen/` | `endcap_sim.py`, `mtag_v24.py`, `mtag_v22.py` (unchanged since v3.0) |

## Reproduce

```
pip install numpy scipy matplotlib reportlab
python run_v37_prereg.py --closure   # gate G0 only
python run_v37_prereg.py             # registered run (after publication; about 40 min on 2 cores)
```

## MD5

```
14e4c89c0f2462ee1c916f0f1a5d2f15  run_v37_prereg.py
895a95d97171ca22901b1b0e47508a7b  run_v36_prereg.py
1091143a097c1998b06cc7f01820cebb  v36_prereg_per_seed.csv
a748663ac862f0180b2de29888a7e784  run_v35_prereg.py
6159dffd3e3e4651a17d98203c2bbb6f  v35_prereg_per_seed.csv
7daa81b2723a1c13df68ee69b428c2d0  frozen/endcap_sim.py
39451a2189d71ec4a9d5990eacb54c6e  frozen/mtag_v24.py
a687701efe4476a999e27b32341c8c39  frozen/mtag_v22.py
51e2c30b8e1def3406c2d1864024d42a  run_v34_prereg.py
67444f7365bf1d6f2375a4cae515c9a1  run_v33_prereg.py
c80d86b3a01469ac8c8edd3104b2f4f2  fitterm_v33.py
c6b7c539ffcaa6fa348953913330dfe4  run_v32_prereg.py
86c676c5600ce758d711be87b880bb4a  pileup_v32.py
bde41591685eeb83ae2201b8327fd635  v34_prereg_per_seed.csv
79950becaef018b35be41a5cea174c26  v32_prereg_per_seed.csv
```

PDF SHA-256: `d573c8a83324524fa4e8755575382a2ea35758141fd3c7bc511b0fff6c929c4e`

## License

Text and figures: CC BY 4.0. Code: MIT.
