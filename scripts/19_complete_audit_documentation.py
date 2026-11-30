"""Consolidate audit provenance; never infer human evidence confirmation."""
import argparse, csv, hashlib, re
from pathlib import Path
from collections import Counter, defaultdict

def read(p):
    with p.open(encoding='utf-8-sig', newline='') as f: return list(csv.DictReader(f))
def write(p, rows):
    with p.open('w', encoding='utf-8-sig', newline='') as f:
        w=csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rows for k in r))); w.writeheader(); w.writerows(rows)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,default=Path('results/manual_audit/manual_audit_reviewed.csv'))
    p.add_argument('--timing',type=Path,default=Path('results/tables/spec_pr_timing_audit.csv'))
    p.add_argument('--evidence-dir',type=Path,default=Path('results/manual_audit/evidence_collection'))
    p.add_argument('--reviewer',required=True)
    p.add_argument('--confirm-all-reviewed',action='store_true')
    p.add_argument('--review-date',default='',help='Actual review date, if known')
    p.add_argument('--force',action='store_true'); a=p.parse_args()
    rows=read(a.source); out=a.source.parent/'manual_audit_documented.csv'; pending=a.source.parent/'manual_audit_documentation_pending.csv'
    for f in (out,pending):
        if f.exists() and not a.force: p.error(f'{f} exists; use --force to replace generated output')
    idx=defaultdict(set)
    keys=('tool','repo_name','pr_number','file_url_sha16')
    for t in read(a.timing): idx[tuple(t[k] for k in keys)+(t['file_path'],)].add(t['timing_class'])
    counts=Counter(); issues=[]
    for r in rows:
        missing=[]; aid=r['audit_id']; m=r['manual_signal_present']; auto=float(r['automated_value'])>0
        if m not in ('0','1'): raise ValueError(f'{aid}: nonbinary manual judgment')
        label=('TP' if auto else 'FN') if m=='1' else ('FP' if auto else 'TN'); counts[label]+=1
        r['provisional_classification']=label
        if a.confirm_all_reviewed:
            r['human_confirmation']='REVIEW_REPORTED_BY_USER'; r['human_reviewer']=a.reviewer
            if a.review_date: r['human_review_date']=a.review_date
        file=a.evidence_dir/(aid+'.txt'); commit=r.get('candidate_commit',''); url=r.get('candidate_url','')
        valid=file.exists() and bool(re.fullmatch('[0-9a-fA-F]{40}',commit)) and ('/blob/'+commit+'/') in url
        if valid:
            r['retrieved_source_sha256']=hashlib.sha256(file.read_bytes()).hexdigest()
            r['retrieved_version']=commit; r['retrieved_url']=url
        else: missing.append('retrieved source provenance')
        timing=idx.get(tuple(r[k] for k in keys)+(r['spec_path'],),set())
        if len(timing)==1: r['timing_assessment']=next(iter(timing))
        else: missing.append('unique timing match')
        # Existing confirmed fields are preserved. Candidate evidence remains separate.
        for k in ('manual_match_valid','spec_version_reviewed','evidence_url','evidence_excerpt','human_confirmation','human_reviewer','human_review_date'):
            if not r.get(k,'').strip(): missing.append(k)
        if r.get('proposed_signal_present')!=m: missing.append('reconcile proposed evidence with manual judgment')
        r['review_status']='DOCUMENTATION_PENDING' if missing else 'DOCUMENTED_REVIEW'
        r['documentation_pending']='; '.join(missing)
        if missing: issues.append({'audit_id':aid,'classification':label,'pending':r['documentation_pending']})
    write(out,rows)
    if issues: write(pending,issues)
    else: pending.write_text('audit_id,classification,pending\n',encoding='utf-8-sig')
    print('Records:',len(rows)); print('Judgment classifications:',dict(counts)); print('Pending documentation:',len(issues)); print('Outputs:',out,pending)
    print('Original worksheet unchanged. Do not interpret reported review as verified evidence completeness.')
if __name__=='__main__': main()