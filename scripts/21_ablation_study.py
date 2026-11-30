"""Exploratory feature ablation using identical repository-grouped folds."""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
import sklearn
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score, balanced_accuracy_score, log_loss
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
GROUPS = {
    'completeness': ['has_requirements','has_purpose','has_dependencies','has_non_goals','has_out_of_scope','has_edge_cases'],
    'verifiability': ['has_acceptance_criteria','has_success_criteria','has_gherkin','n_scenario_blocks'],
    'unresolved': ['n_todo','has_open_questions','n_needs_clarification','has_unfilled_placeholder'],
}
FEATURES = sum(GROUPS.values(), [])
KEY = ['tool','repo_name','pr_number']
METRICS = ['roc_auc','average_precision','balanced_accuracy','log_loss']
SEED = 42

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT/'results/tables/rq2_pr_level_data.csv')
    parser.add_argument('--out', type=Path, default=ROOT/'results/phase3')
    parser.add_argument('--figures', type=Path, default=ROOT/'results/figures')
    args = parser.parse_args()
    df = pd.read_csv(args.input, dtype={k:'string' for k in KEY})
    if df[KEY].isna().any().any() or df.duplicated(KEY).any():
        raise ValueError('Missing or duplicate PR keys')
    for c in FEATURES + ['code_changed','touches_code']:
        df[c] = pd.to_numeric(df[c], errors='raise')
        if not df[c].isin([0,1]).all():
            raise ValueError(f'Missing or nonbinary values: {c}')
    if not df.code_changed.eq(df.touches_code).all():
        raise ValueError('Outcome mismatch')
    df = df.sort_values(KEY).reset_index(drop=True)
    y = df.code_changed.to_numpy(dtype=int)
    groups = df.repo_name.str.strip().str.lower().to_numpy()
    if any(g == '' for g in groups): raise ValueError('Empty repository name')
    folds = list(StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED).split(df,y,groups))
    configs = [('full','baseline',FEATURES),('null','baseline',[])]
    configs += [('without_'+k,'category',[f for f in FEATURES if f not in v]) for k,v in GROUPS.items()]
    configs += [('without_'+f,'signal',[x for x in FEATURES if x != f]) for f in FEATURES]
    rows, audit = [], []
    for fold,(tr,te) in enumerate(folds,1):
        assert not set(groups[tr]) & set(groups[te])
        if len(np.unique(y[tr])) != 2 or len(np.unique(y[te])) != 2:
            raise ValueError(f'Fold {fold} lacks both outcome classes')
        audit.append(dict(fold=fold,n_train=len(tr),n_test=len(te),train_repos=len(set(groups[tr])),test_repos=len(set(groups[te])),train_prevalence=y[tr].mean(),test_prevalence=y[te].mean()))
        for name,kind,features in configs:
            if features:
                model = LogisticRegression(C=1.0,solver='lbfgs',max_iter=1000,random_state=SEED)
                model.fit(df.loc[tr,features],y[tr])
                p = model.predict_proba(df.loc[te,features])[:,1]
            else:
                p = np.full(len(te),y[tr].mean())
            rows.append(dict(configuration=name,kind=kind,n_features=len(features),fold=fold,roc_auc=roc_auc_score(y[te],p),average_precision=average_precision_score(y[te],p),balanced_accuracy=balanced_accuracy_score(y[te],p>=.5),log_loss=log_loss(y[te],p,labels=[0,1])))
    scores = pd.DataFrame(rows)
    base = scores[scores.configuration.eq('full')].set_index('fold')
    for m in METRICS:
        scores['delta_'+m] = scores[m] - scores.fold.map(base[m])
    summary = scores.groupby(['configuration','kind','n_features'],sort=False).agg(**{m+'_mean':(m,'mean') for m in METRICS},**{m+'_sd':(m,'std') for m in METRICS},**{'delta_'+m+'_mean':('delta_'+m,'mean') for m in METRICS}).reset_index()
    args.out.mkdir(parents=True,exist_ok=True); args.figures.mkdir(parents=True,exist_ok=True)
    scores.to_csv(args.out/'ablation_fold_results.csv',index=False)
    pd.DataFrame(audit).to_csv(args.out/'ablation_fold_audit.csv',index=False)
    summary.to_csv(args.out/'ablation_baseline_results.csv',index=False)
    for kind in ['category','signal']:
        sub = summary[summary.kind.eq(kind)]
        sub.to_csv(args.out/f'ablation_{kind}_results.csv',index=False)
        plot = sub.sort_values('delta_roc_auc_mean')
        fig,ax = plt.subplots(figsize=(9,max(3,len(plot)*.38+1.5)))
        ax.barh(plot.configuration.str.replace('without_','',regex=False),plot.delta_roc_auc_mean)
        ax.axvline(0,color='black',linewidth=.8)
        ax.set_xlabel('Mean ROC-AUC difference (reduced minus full)')
        ax.set_title(f'{kind.title()} ablation: paired repository-grouped folds')
        fig.tight_layout(); fig.savefig(args.figures/f'ablation_{kind}_comparison.png',dpi=200); plt.close(fig)
    print(f'PRs={len(df)}, repositories={len(set(groups))}, code-changing={y.sum()}, sklearn={sklearn.__version__}, seed={SEED}')
    print(summary[['configuration','n_features','roc_auc_mean','average_precision_mean','balanced_accuracy_mean','log_loss_mean','delta_roc_auc_mean']].to_string(index=False))
    print(f'Saved {len(scores)} fold evaluations; differences are reduced minus full, not causal effects or significance tests.')

if __name__ == '__main__':
    main()