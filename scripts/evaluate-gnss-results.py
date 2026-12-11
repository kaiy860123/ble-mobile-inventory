"""Evaluate fixed Target truth AFTER solving; never fit or modify a model."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np

def evaluate(result_directory, truth_file, output):
    root=Path(result_directory);truth_path=Path(truth_file);out=Path(output)
    if out.exists():raise ValueError('Evaluation output must be new')
    truth=json.loads(truth_path.read_text(encoding='utf-8'))
    for item in truth.values():
        if set(item)!= {'x_m','y_m'} or not all(math.isfinite(float(v)) for v in item.values()):raise ValueError('Truth requires finite XY only')
    summary=json.loads((root/'summary.json').read_text(encoding='utf-8'))
    errors={k:[] for k in truth};seen=set()
    for raw in (root/'estimates.jsonl').read_text(encoding='utf-8').splitlines():
        row=json.loads(raw);key=row['device_id'];stamp=row.get('position_at')
        if key not in truth or row['quality']!='valid' or stamp is None or (key,stamp) in seen:continue
        seen.add((key,stamp));pos=row['position'];t=truth[key]
        if not all(math.isfinite(float(pos[k])) for k in ('x_m','y_m')):raise ValueError('Estimate requires finite XY')
        errors[key].append(math.hypot(pos['x_m']-t['x_m'],pos['y_m']-t['y_m']))
    metrics={}
    for key,values in errors.items():
        e=np.array(values)
        metrics[key]={'n':len(e),'mae_m':float(e.mean()) if len(e) else None,'rmse_m':float(np.sqrt(np.mean(e**2))) if len(e) else None,
                      'p50_m':float(np.percentile(e,50)) if len(e) else None,'p95_m':float(np.percentile(e,95)) if len(e) else None}
    result={'origin':summary['origin'],'position_kind':summary['position_kind'],'algorithm':summary['algorithm'],'metrics':metrics,
            'truth_used_by_solver':False,'formal_success_rate':None,'note':'No preregistered evaluation grid in this wiring example.',
            'sha256':{str(p.name):hashlib.sha256(p.read_bytes()).hexdigest() for p in (root/'estimates.jsonl',truth_path)}}
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('result');p.add_argument('--truth',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    print(json.dumps(evaluate(a.result,a.truth,a.output)))

if __name__=='__main__':main()
