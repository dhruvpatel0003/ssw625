# SpecMine Empirical Study — Reproduction Guide (Phase 1–4)

## 1. Study scope and research questions

**Study title:** *Do Complete and Verifiable Software Specifications Lead to Smoother Spec-to-Code Implementation? An Empirical Study Using SpecMine*

This observational study examines 14 automatically extracted specification-content indicators and their association with pull-request (PR) code co-change. The title asks a broader question than the available measurements: whether code changes occur, and how many code files are changed, **do not directly measure implementation smoothness, quality, productivity, or causation**.

- **RQ1:** How frequently do completeness, verifiability, and unresolved-information signals occur in distinct matched specifications?
- **RQ2:** How are those signals associated with whether matched PRs change code and with the number of code files changed?

**Units of analysis:** RQ1 deduplicates by matched specification identifier; RQ2 groups by `(tool, repo_name, pr_number)` and marks a signal present if **any** matched specification for that PR contains it.

## 2. Dataset and provenance

Download the SpecMine dataset from the team's recorded Zenodo source: <https://zenodo.org/records/22102780>. Confirm the precise dataset version, record, licensing, and checksums against the actual files before final submission. 

Store the following **five** files under `data/` with these exact names:

| File | Purpose | Previously observed rows (verify locally) |
|---|---|---:|
| `spec_files.parquet` | Specification records and file identifiers | 470,795 |
| `spec_content_features.parquet` | Extracted content features | 468,307 |
| `spec_file_commits.parquet` | Recorded specification commit history | 780,335 |
| `pull_requests.parquet` | PR metadata and outcomes | 5,992 |
| `pr_files.parquet` | PR-file records | 348,141 |

## 3. Repository layout

```text
ssw625-SpecMine-Study/
├── README.md
├── requirements.txt                 # Create and verify pinned dependencies
├── data/                            # Five input Parquet files (local)
├── scripts/
│   ├── 01_inspect_dataset.py
│   ├── 02_match_spec_pr.py
│   ├── 03_timing_audit.py
│   ├── 04_rq1_analysis.py
│   ├── 05_rq2_analysis.py
│   ├── 06_validate_results.py
│   ├── 07_generate_figures.py
│   ├── 08_historical_version_audit.py
│   ├── 09_retrieve_historical_specs.py
│   ├── 10_historical_features.py
│   ├── 11_statistical_robustness.py
│   ├── 12_prepare_manual_audit.py
│   ├── 13_analyze_manual_audit.py
│   ├── 14_timing_sensitivity.py
│   ├── 15_matching_coverage.py
│   ├── 16_interpretation_review.py
│   ├── 17_collect_manual_audit_evidence.py
│   ├── 18_finalize_manual_audit.py
│   ├── 19_complete_audit_documentation.py
│   ├── 20_matching_coverage_sensitivity.py
│   └── 21_ablation_study.py
└── results/
    ├── tables/                       # Core analysis and audit outputs
    ├── figures/                      # Generated plots
    │   ├── ablation_category_comparison.png
    │   └── ablation_signal_comparison.png
    ├── manual_audit/                 # Manual-review worksheet and analysis
    ├── phase3/
    │   ├── ablation_baseline_results.csv
    │   ├── ablation_category_results.csv
    │   ├── ablation_signal_results.csv
    │   ├── ablation_fold_results.csv
    │   └── ablation_fold_audit.csv
    └── ...

```

The structure lists expected artifacts, **not a verified inventory**. Some Phase 3 scripts were prepared separately; ensure they are actually included before publishing this layout.

## 4. Environment setup (Windows PowerShell)

Recorded Python: 3.13.7; 21 pinned packages in requirements.txt.

Windows PowerShell:

```bash

python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

```

macOS/Linux (use Python 3.13.7):

```bash

python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

```

Verification:

```bash

python --version
python -m pip check
python -m compileall -q scripts
python -c "import pandas, numpy, pyarrow, matplotlib, requests, scipy, seaborn, sklearn; print('All imports successful')"

```

These are the packages identified in the existing workflow; additional imports may require packages not listed here. Create a tested, pinned `requirements.txt` for a reproducible release. To capture your environment for review:

```powershell

python -m pip freeze > environment_snapshot.txt
python -m compileall -q scripts

```

If activation is blocked, invoke `.venv\Scripts\python.exe` instead of `python`.

## 5. Run scripts individually — core study

Run from the **project root**, in order; later scripts may depend on earlier output files. No `run_all.py` or `run_pipeline.py` is provided.

```powershell
python scripts/01_inspect_dataset.py
python scripts/02_match_spec_pr.py
python scripts/03_timing_audit.py
python scripts/04_rq1_analysis.py
python scripts/05_rq2_analysis.py
python scripts/06_validate_results.py
python scripts/07_generate_figures.py
```

Expected core artifacts (confirm actual filenames against the code):

| Artifact | Purpose |
|---|---|
| `results/tables/dataset_schema.txt` | Input schema inspection |
| `results/tables/spec_pr_match_audit.csv` | Matching counts and exclusions |
| `results/tables/spec_pr_analysis_sample.csv` | Matched spec–PR records |
| `results/tables/spec_pr_timing_audit.csv` | File-level and historical timing audit |
| `results/tables/timing_summary.csv` | Timing classification counts |
| `results/tables/rq1_signal_frequencies.csv` | RQ1 signal frequencies |
| `results/tables/rq2_associations.csv` | RQ2 signal comparisons |
| `results/tables/rq2_pr_level_data.csv` | One row per matched PR; input to Phase 3 sensitivity |
| `results/figures/` | Plots; inspect actual names |

**Previously recorded matching audit:** 30,107 PR specification-file entries; 22,756 matched; 7,351 unmatched; 16,150 distinct matched specs; Retain recorded matching counts. 

Add checkpoints: 576 repositories; 4,638 / 5,725 code-changing PRs (81.01%). Table 3: use rq2_associations.csv, median_code_files, calculated from n_code_outside only among touches_code = 1. 

Do not substitute n_code_files. Retain the 14 signal definitions.

## 6. Signals and outcome definitions

| Category | Signal columns |
|---|---|
| Completeness | `has_requirements`, `has_purpose`, `has_dependencies`, `has_non_goals`, `has_out_of_scope`, `has_edge_cases` |
| Verifiability | `has_acceptance_criteria`, `has_success_criteria`, `has_gherkin`, `n_scenario_blocks` |
| Unresolved information | `n_todo`, `has_open_questions`, `n_needs_clarification`, `has_unfilled_placeholder` |

For `has_*` columns, presence is a positive flag; for `n_*` columns, presence means count > 0. Validate missing-value treatment in the scripts before interpreting counts.

- `touches_code` / `code_changed`: binary code-change outcome.
- `n_code_outside` / `code_file_count`: number of code files outside the specification directory in the implemented RQ2 analysis.
- `n_code_files`: a separate dataset field; **do not substitute** it for `n_code_outside` in reporting.
- PR additions/deletions are descriptive PR metrics, not proof of specification quality.

## 7. Historical and robustness analyses (Scripts 08–11)

```powershell
python scripts/08_historical_version_audit.py
python scripts/09_retrieve_historical_specs.py
python scripts/10_historical_features.py
python scripts/11_statistical_robustness.py
```

- Script 09 retrieves a **pilot sample** of historical GitHub file versions (earlier configuration: `MAX_RECORDS = 50`); it does **not** reconstruct the complete dataset. Internet access and GitHub availability/rate limits can affect results. Where supported by the script, provide `GITHUB_TOKEN` as an environment variable.
- Script 10 uses exploratory historical feature rules; they are **not validated as equivalent** to SpecMine's original feature extractor. Differences are not automatically detector errors.
- Script 11's bootstrap count was originally 100
 **Check the actual `N_BOOTSTRAP`, random seed, and resampling unit in the submitted source and record the configuration used for each output.** A larger repetition count alone does not make resampling repository-aware.
- Previously named outputs include `historical_version_audit.csv`, `historical_retrieval_results.csv`, `historical_feature_agreement.csv`, `rq2_robustness_results.csv`, and `rq2_timing_sensitivity.csv` under `results/tables/`; verify their actual paths.

### Historical timing caveat

Earlier timing audit counts among 22,756 matched entries: 7,408 captured-last-commit-before-PR, 6,451 existed-before-PR-with-later-edits, 8,895 first-recorded-after-PR, and 2 inconsistent dates. Recorded historical pre-PR commits existed for 13,519 entries. A separate check flagged 341 discrepancies between file-level pre-PR classifications and recorded historical first commits. These are **timing-definition discrepancies**, not proven dataset errors. Pre-PR file existence does **not** show that today's extracted signal was present before coding began.

## 8. Phase 3: Manual audit (Scripts 12, 17-19, 13)

```bash

python scripts/12_prepare_manual_audit.py
python scripts/17_collect_manual_audit_evidence.py

```

[Human review: preserve reviewed CSV; inspect file/commit and evidence. Do not overwrite existing judgments.]

```bash

python scripts/18_finalize_manual_audit.py
python scripts/19_complete_audit_documentation.py --reviewer "SSW625-GRP" --confirm-all-reviewed
python scripts/13_analyze_manual_audit.py

```

[Confirmation flag only after actual review; --force on Script 18 only if intentionally replacing reviewed records.]

For each reviewed case, record PR URL/ID, file path, inspected commit or SHA, extracted signal, manual classification, quoted evidence location, reviewer notes, and whether the inspected version matches the feature extraction target. True/false positive/negative labels require comparable versions and definitions. Report unresolved examples transparently.

## 9. Phase 3: Timing sensitivity (Script 14)

Required inputs in `results/tables/`:

```text
rq2_pr_level_data.csv
spec_pr_timing_audit.csv
historical_version_audit.csv
```

Run:

```powershell
python scripts/14_timing_sensitivity.py
```

Expected outputs:

```text
results/phase3/timing_sensitivity_populations.csv
results/phase3/timing_sensitivity_rq2.csv
```

The **submitted Scripts 14 and 16 (verified together on the bundled data)** use population labels `all_matched`, `all_specs_pre_pr_history`, and `all_specs_consistent_pre_pr_history`. Script 14 emits `rate_present`, `rate_absent`, `rate_difference`, `median_files_present_code_changing`, and `median_files_absent_code_changing`. Script 16 expects these exact names. An older `results/tables/timing_sensitivity_rq2.csv` uses a different schema (`rate_difference_present_minus_absent` and population labels without `_history`); do not substitute that older file for the regenerated `results/phase3/timing_sensitivity_rq2.csv`.

Recorded checkpoints:

| Population | PRs | Code-changing PRs | Rate |
|---|---:|---:|---:|
| `all_matched` | 5,725 | 4,638 | 81.01% |
| `all_specs_pre_pr_history` | 2,234 | 1,840 | 82.36% |
| `all_specs_consistent_pre_pr_history` | 1,906 | 1,561 | 81.90% |

42 comparisons; retain existing schema compatibility warning for Script 16.

## 10. Matching coverage and sensitivity (Scripts 15 and 20)

```bash

python scripts/15_matching_coverage.py
python scripts/20_matching_coverage_sensitivity.py

```

Inputs to Script 20:

results/tables/rq2_pr_level_data.csv

results/phase3/matching_coverage_by_pr.csv

Outputs in results/phase3/:

matching_coverage_sensitivity_rq2.csv
matching_coverage_signal_comparison.csv
matching_coverage_population_summary.csv

Coverage: 3971 complete, 1754 partial, 262 no match (5987 PRs).
Sensitivity: 5725 full vs 3971 complete; 28 comparisons.
Code-changing: 4638 (81.01%) vs 3170 (79.83%).

## 11. Phase 3: Interpretation review (Script 16)

Run after Script 14:

```powershell
python scripts/16_interpretation_review.py
```

Expected output: `results/phase3/interpretation_review.csv`.

**Verified compatibility:** The uploaded Script 16 correctly expects the schema emitted by uploaded Script 14. Its configuration is:

```python
metric = "rate_difference"
population_order = [
    "all_matched",
    "all_specs_pre_pr_history",
    "all_specs_consistent_pre_pr_history",
]
```

Script 16 flags directional changes and small groups; its group-size threshold is an exploratory warning, **not** a statistical significance test. The uploaded Scripts 14 and 16 were executed together successfully on the ZIP-bundled tables, producing 42 timing comparisons and 14 interpretation rows. This verifies this downstream pair, not the complete 01–16 pipeline.

## 12. White-box diagrams and figures

The Phase 3 report should include **implementation-grounded** diagrams explaining:

1. **Matching:** PR specification-file selection → repository/path matching → ambiguous/unmatched exclusions → feature join by `file_url_sha16` → PR join by `(tool, repo_name, pr_number)`.
2. **RQ1/RQ2:** matched records → distinct-spec deduplication for RQ1 versus PR aggregation for RQ2 → signal prevalence and code-change comparisons.
3. **Timing sensitivity:** historical commit comparison → conservative PR population filters → recomputed RQ2 associations → full-versus-restricted comparisons.

The diagrams are maintained as separate figure artifacts or embedded in the Phase 3 document. **Check each arrow and exclusion rule against actual code**; do not present a proposed diagram as verified implementation. Export diagrams to `results/figures/` or another clearly documented folder, and label them consistently in the report.

## 13. Paper to Code

| Paper result | Script | Artifact |
|---|---|---|
| Dataset | 01 | `dataset_schema.txt` |
| Matching | 02 | `spec_pr_match_audit.csv` |
| Table 2 | 04 | `rq1_signal_frequencies.csv` |
| Table 3 | 05 | `rq2_associations.csv` |
| Core figures | 05, 07 | `results/figures/` |
| Historical timing | 08 | `historical_version_audit.csv` |
| Historical agreement | 10 | `historical_feature_agreement.csv` |
| Bootstrap | 11 | `rq2_robustness_results.csv` |
| Table 4 and signal timing | 14 | `timing_sensitivity_populations.csv`; `timing_sensitivity_rq2.csv` |
| Coverage | 15 | `matching_coverage_by_pr.csv` |
| Interpretation | 16 | `interpretation_review.csv` |
| Manual audit | 12, 13, 17–19 | `results/manual_audit/` |
| Matching sensitivity | 20 | `matching_coverage_sensitivity_rq2.csv` |
| Ablation configuration summaries | 21 | `ablation_baseline_results.csv` |
| Category ablation | 21 | `ablation_category_results.csv` |
| Individual signal ablation | 21 | `ablation_signal_results.csv` |
| Fold-level evaluation | 21 | `ablation_fold_results.csv` |
| Repository separation audit | 21 | `ablation_fold_audit.csv` |
| Ablation figures | 21 | `ablation_*_comparison.png` |

## 14. Related work, validity, and interpretation boundaries

The report's Related Work comparison should record for each cited study: bibliographic reference, objective, dataset, method, principal findings, limitations, and difference from this study. **Verify claims against the original papers**; an unverified thematic summary is not a literature review.

Four required validity categories:

| Category | Study-specific concern |
|---|---|
| Conclusion validity | Small signal groups, multiple comparisons, repository-correlated PRs, bootstrap uncertainty |
| Internal validity | PR/spec temporal ordering, project/PR confounding, unmatched specification entries |
| Construct validity | Automated signal semantics; code-file counts are not implementation smoothness; historical extractor mismatch |
| External validity | SpecMine repository selection, format and workflow differences, limited transfer to other projects |

Report associations, denominators, uncertainty, and sensitivity checks. **Do not assert causation, lower defect rates, faster delivery, or smoother implementation without measuring those outcomes.**

## 15. Reproducibility and quality checks

```powershell
# Check syntax only; this does not execute experiments.
python -m compileall -q scripts

# Review outputs and file sizes.
Get-ChildItem .\results -Recurse -File | Select-Object FullName, Length

# Record the working environment.
python -m pip freeze > environment_snapshot.txt
```

Before submission, independently verify:

- All scripts referenced here exist, and their filenames and execution order are correct.
- Each documented command runs from a clean environment with the specified five Parquet inputs.
- Required intermediate outputs are generated and downstream scripts read the correct columns.
- Dataset provenance, dependencies, random seeds, bootstrap count, and GitHub retrieval limits are recorded.
- Matching/timing denominators and RQ1/RQ2 figures agree with regenerated outputs.
- Historical and manual audit caveats are accurately disclosed.
- The report includes inspected evidence, three white-box diagrams, Related Work comparison, four validity categories, conclusions, and future work.
- Source-code reproduction is **tested**, not inferred from syntax checks alone.

## 16. Ablation Study

| Parameter | Configuration |
|---|---|
| Input | `results/tables/rq2_pr_level_data.csv` |
| Input generator | Script 05 |
| Population | 5,725 PRs |
| Repositories | 576 |
| Features | 14 binary specification signals |
| Outcome | `code_changed`, verified against `touches_code` |
| Model | L2-regularized logistic regression |
| Solver | `lbfgs` |
| Regularization parameter | `C = 1.0` |
| Maximum iterations | 1,000 |
| Validation | `StratifiedGroupKFold` |
| Grouping | Repository name |
| Folds | 5 |
| Random seed | 42 |
| Classification threshold | 0.5 |
| Configurations | 19 |
| Total fold evaluations | 95 |

**Checkpoints**

| Measurement | Expected result |
|---|---|
| Ablation input PRs | 5,725 |
| Ablation repositories | 576 |
| Ablation features | 14 |
| Ablation configurations | 19 |
| Repository-grouped folds | 5 |
| Fold evaluations | 95 |
| Category ablations | 3 |
| Individual signal ablations | 14 |

### 16.1 Execution and prerequisites

- Complete Script 05 and retain `results/tables/rq2_pr_level_data.csv`.
- Install scikit-learn using the pinned `requirements.txt` in the active environment. Verify the installed version with `python -m pip show scikit-learn`.
- Run from the project root:

```bash
python scripts/21_ablation_study.py
```

### 16.2 Experiment configurations

| Configuration | Retained features | Experiments |
|---|---:|---:|
| Full model | 14 | 1 |
| Null baseline | 0 | 1 |
| Without completeness | 8 | 1 |
| Without verifiability | 10 | 1 |
| Without unresolved information | 10 | 1 |
| Individual signal removal | 13 | 14 |
| Total | — | 19 |

### 16.3 Validation and metrics

- Identical five shuffled stratified repository-grouped folds for every configuration; repository names are stripped and lowercased before grouping.
- No training/test repository overlap within a fold; both outcome classes required in each partition.
- Null baseline: constant probability equal to the training fold's code-change prevalence.
- Metrics: ROC-AUC, average precision, balanced accuracy (threshold 0.5), and log loss.
- Outputs include unweighted fold means, sample standard deviations and paired differences relative to the full model.
- Difference convention: reduced model minus full model. Positive ROC-AUC differences indicate improved discrimination after removal; negative log-loss differences indicate improved probability estimates.

### 16.4 Generated artifacts

| Output path | Purpose |
|---|---|
| `results/phase3/ablation_baseline_results.csv` | All 19 configuration summaries |
| `results/phase3/ablation_category_results.csv` | Three category ablations |
| `results/phase3/ablation_signal_results.csv` | Fourteen individual ablations |
| `results/phase3/ablation_fold_results.csv` | 95 fold evaluations and paired differences |
| `results/phase3/ablation_fold_audit.csv` | Fold sizes, repository counts and outcome prevalence |
| `results/figures/ablation_category_comparison.png` | Category-level ROC-AUC differences |
| `results/figures/ablation_signal_comparison.png` | Individual signal ROC-AUC differences |

### 16.5 Recorded numerical checkpoints

Reference results from the supplied ablation CSVs; verify against the submitted environment and local execution.

| Configuration | Mean ROC-AUC | Mean average precision | Mean balanced accuracy | Mean log loss |
|---|---:|---:|---:|---:|
| `full` | 0.4746 | 0.7976 | 0.5008 | 0.4987 |
| `null` | 0.5000 | 0.8101 | 0.5000 | 0.4860 |
| `without_completeness` | 0.4646 | 0.7972 | 0.5001 | 0.4952 |
| `without_verifiability` | 0.4838 | 0.7993 | 0.4998 | 0.4942 |
| `without_unresolved` | 0.4946 | 0.8079 | 0.5018 | 0.4951 |

Individual signal checkpoints (mean ROC-AUC difference, reduced minus full):

| Removed signal | Difference |
|---|---:|
| `has_requirements` | +0.00537 |
| `has_purpose` | -0.00116 |
| `has_dependencies` | +0.00371 |
| `has_non_goals` | -0.01596 |
| `has_out_of_scope` | -0.01304 |
| `has_edge_cases` | +0.02318 |
| `has_acceptance_criteria` | +0.00470 |
| `has_success_criteria` | -0.00586 |
| `has_gherkin` | +0.00935 |
| `n_scenario_blocks` | -0.00082 |
| `n_todo` | +0.00007 |
| `has_open_questions` | +0.00444 |
| `n_needs_clarification` | -0.00038 |
| `has_unfilled_placeholder` | -0.00050 |

Interpretation boundaries: exploratory feature contribution only; no causal or prospective prediction claim. The full model and all feature-removal configurations have mean ROC-AUC below 0.5 in the recorded run. The original descriptive RQ2 associations remain separate from these predictive evaluations.

## 17. Troubleshooting

| Symptom | Check |
|---|---|
| `FileNotFoundError` | Run from project root; confirm `data/` and `results/tables/` filenames. |
| `ModuleNotFoundError` | Activate the correct virtual environment and install the missing package. |
| Script 16 reports missing `rate_difference` | Run the uploaded Script 14 first; do not use the older `results/tables/timing_sensitivity_rq2.csv` with a different schema. |
| Script 16 reports missing population | Use the regenerated `results/phase3/timing_sensitivity_rq2.csv`, whose labels end in `_history`. |
| Script 14 fails a uniqueness or coverage assertion | Inspect duplicate PR/spec keys and unmatched history records; do not suppress the assertion without auditing. |
| GitHub retrieval fails or returns incomplete results | Check network access, rate limits, token permissions, and pilot sample size. |
| Output differs from reported numbers | Record dataset version, input hashes, code revision, parameters, and any filtering changes before interpreting differences. |

## 18. Known limitations and outstanding work

- Manual audit: 40 provisional judgments.
- Bootstrap: 100 replicates, not the larger recommended run.
- Historical extraction: pilot; extractor equivalence unestablished.
- Matching sensitivity: completed; does not eliminate selection bias.
- Ablation measures predictive contribution, not causal effects.
- Only one model family and one fixed validation configuration were evaluated.
- Model hyperparameters were not optimized.
- Performance differences are descriptive and not statistical significance tests.
- Captured specification characteristics may not have existed before implementation.
- Predictive performance across held-out repositories does not invalidate the descriptive RQ2 associations.
