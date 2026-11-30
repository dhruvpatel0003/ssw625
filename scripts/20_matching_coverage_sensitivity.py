from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / 'results' / 'tables'
OUT = ROOT / 'results' / 'phase3'
KEY = ['tool', 'repo_name', 'pr_number']
SIGNALS = {
    'Completeness': ['has_requirements', 'has_purpose', 'has_dependencies', 'has_non_goals', 'has_out_of_scope', 'has_edge_cases'],
    'Verifiability': ['has_acceptance_criteria', 'has_success_criteria', 'has_gherkin', 'n_scenario_blocks'],
    'Unresolved information': ['n_todo', 'has_open_questions', 'n_needs_clarification', 'has_unfilled_placeholder'],
}

def main():
    prs = pd.read_csv(TABLES / 'rq2_pr_level_data.csv', dtype={k: 'string' for k in KEY})
    coverage = pd.read_csv(OUT / 'matching_coverage_by_pr.csv', dtype={k: 'string' for k in KEY})
    for frame in (prs, coverage):
        if frame[KEY].isna().any().any() or frame.duplicated(KEY).any():
            raise ValueError('Missing or duplicate PR keys.')
    data = prs.merge(coverage[KEY + ['coverage_category']], on=KEY, how='left', validate='one_to_one', indicator=True)
    if not data['_merge'].eq('both').all():
        raise ValueError('Some RQ2 PRs lack coverage records.')
    if not data.coverage_category.isin(['complete_match', 'partial_match']).all():
        raise ValueError('Unexpected coverage category in RQ2 sample.')
    for col in ['code_changed', 'code_file_count'] + [s for ss in SIGNALS.values() for s in ss]:
        data[col] = pd.to_numeric(data[col], errors='raise')
    if not data.code_changed.dropna().isin([0, 1]).all():
        raise ValueError('Nonbinary code_changed values.')
    populations = {'all_matched': data, 'complete_match': data[data.coverage_category.eq('complete_match')]}
    rows, summary = [], []
    for population, frame in populations.items():
        valid = frame[frame.code_changed.isin([0, 1])]
        summary.append(dict(population=population, n_prs=len(frame), n_valid_outcomes=len(valid), n_code_changing=int(valid.code_changed.sum()), code_change_rate_pct=100*valid.code_changed.mean()))
        for dimension, signals in SIGNALS.items():
            for signal in signals:
                if not frame[signal].dropna().isin([0, 1]).all():
                    raise ValueError(f'Nonbinary signal: {signal}')
                row = dict(population=population, dimension=dimension, signal=signal, n_missing_signal=int(frame[signal].isna().sum()), n_invalid_outcome=len(frame)-len(valid))
                for value, label in [(0, 'absent'), (1, 'present')]:
                    group = valid[valid[signal].eq(value)]
                    changed = group[group.code_changed.eq(1)]
                    counts = changed.code_file_count.dropna()
                    row.update({f'n_{label}':len(group), f'n_code_changing_{label}':len(changed), f'code_change_rate_{label}_pct':100*len(changed)/len(group) if len(group) else np.nan, f'n_code_changing_with_count_{label}':len(counts), f'median_outside_code_files_{label}':counts.median(), f'mean_outside_code_files_{label}':counts.mean()})
                row['rate_difference_pp'] = row['code_change_rate_present_pct'] - row['code_change_rate_absent_pct']
                rows.append(row)
    results = pd.DataFrame(rows)
    comparison = results.pivot(index=['dimension','signal'], columns='population', values='rate_difference_pp').reset_index()
    comparison['difference_complete_minus_all_pp'] = comparison.complete_match - comparison.all_matched
    comparison['same_direction'] = (np.sign(comparison.complete_match) == np.sign(comparison.all_matched)).where(comparison.complete_match.notna() & comparison.all_matched.notna())
    OUT.mkdir(parents=True, exist_ok=True)
    results.to_csv(OUT/'matching_coverage_sensitivity_rq2.csv', index=False)
    comparison.to_csv(OUT/'matching_coverage_signal_comparison.csv', index=False)
    pd.DataFrame(summary).to_csv(OUT/'matching_coverage_population_summary.csv', index=False)
    print(pd.DataFrame(summary).to_string(index=False))
    print(comparison.to_string(index=False))
    print(f'Saved {len(results)} comparisons to {OUT}')
    if len(data) != 5725 or len(populations['complete_match']) != 3971:
        print('WARNING: Population sizes differ from the previously reported study counts.')

if __name__ == '__main__':
    main()
