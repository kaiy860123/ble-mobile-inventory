"""Compare causal filter cascades with frozen latency budgets and new data."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import statistics
import numpy as np
from ble_inventory.rssi_cascade import RssiCascade, cascade_configs

spec=importlib.util.spec_from_file_location('_single_filter_metrics',Path(__file__).with_name('benchmark-rssi-filters.py'))
metrics=importlib.util.module_from_spec(spec)
spec.loader.exec_module(metrics)


def replay(config,samples):
    filt=RssiCascade(**config)
    return np.array([filt.add(float(t),float(x)) for t,x in samples])


# Reuse identical metrics/scenarios in this private module instance. No source
# file or application filter is changed, preserving the first experiment freeze.
metrics.replay=replay
BASELINES=('raw','current_m3_ema065','previous_median9')
BUDGETS={'fast':3,'balanced':5,'stationary':10}


def snapshot():
    paths=['src/ble_inventory/rssi_cascade.py','src/ble_inventory/rssi_denoising.py','scripts/benchmark-rssi-cascades.py','scripts/benchmark-rssi-filters.py','docs/testing/rssi-cascade.md']
    return {p:metrics.digest(p) for p in paths}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['select','validate'])
    parser.add_argument('--raw',type=Path,action='append',required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--freeze',type=Path)
    args=parser.parse_args()
    if args.out.exists():raise ValueError('Output already exists')
    raw=[json.loads(p.read_text(encoding='utf-8')) for p in args.raw]
    if any(r['duration_seconds']<179 for r in raw):raise ValueError('Incomplete recording')
    common={'created_at_utc':datetime.now(timezone.utc).isoformat(),'code_hashes':snapshot(),'raw_hashes':[metrics.digest(p) for p in args.raw],'numpy':np.__version__}
    configs=cascade_configs()
    if args.action=='select':
        data=[metrics.streams(r,0,180) for r in raw]
        results={}
        for name,config in configs.items():
            physical=[metrics.physical(config,d) for d in data]
            results[name]={'config':config,'physical_runs':physical,'mean_run_median_std_db':statistics.mean(r['median_std_db'] for r in physical),'mean_run_median_abs_shift_db':statistics.mean(r['median_abs_relative_shift_db'] for r in physical),'synthetic':metrics.dynamic(config)}
        selected={}
        for profile,budget in BUDGETS.items():
            eligible=[name for name,r in results.items() if name not in BASELINES and r['synthetic']['clean_step_max_delay_s'] is not None and r['synthetic']['clean_step_max_delay_s']<=budget and r['mean_run_median_abs_shift_db']<=3]
            if not eligible:raise ValueError('No candidate for '+profile)
            selected[profile]=min(eligible,key=lambda n:(results[n]['mean_run_median_std_db'],results[n]['synthetic']['median_noisy_rmse_db']))
        result={**common,'role':'development_replay','selected':selected,'results':results,'latency_budgets_s':BUDGETS}
        freeze={**common,'frozen_at_utc':common['created_at_utc'],'selected':selected,'configs':{name:configs[name] for name in set(selected.values())},'latency_budgets_s':BUDGETS}
        args.out.mkdir(parents=True)
        (args.out/'freeze.json').write_text(json.dumps(freeze,ensure_ascii=False,indent=2),encoding='utf-8')
    else:
        if len(raw)!=1 or args.freeze is None:raise ValueError('One new recording and freeze required')
        freeze=json.loads(args.freeze.read_text(encoding='utf-8'))
        if freeze['code_hashes']!=snapshot():raise ValueError('Sources changed after freeze')
        if datetime.fromisoformat(raw[0]['started_at_utc'])<=datetime.fromisoformat(freeze['frozen_at_utc']):raise ValueError('Requires recording after freeze')
        selected=freeze['selected'];picked={name:configs[name] for name in BASELINES}
        picked.update(freeze['configs'])
        data=metrics.streams(raw[0],0,180)
        results={name:{'config':c,'physical':metrics.physical(c,data),'synthetic':metrics.dynamic(c)} for name,c in picked.items()}
        verdicts={}
        for profile,name in selected.items():
            r=results[name];p=r['physical'];old=results['current_m3_ema065']['physical'];med9=results['previous_median9']['physical']
            reduction=100*(1-p['median_std_db']/old['median_std_db'])
            extra=100*(1-p['median_std_db']/med9['median_std_db'])
            old_by={d['address']:d['std_db'] for d in old['devices']};m9_by={d['address']:d['std_db'] for d in med9['devices']}
            delay=r['synthetic']['clean_step_max_delay_s']
            verdicts[profile]={'name':name,'latency_budget_s':freeze['latency_budgets_s'][profile],'std_reduction_vs_current_pct':reduction,'std_reduction_vs_median9_pct':extra,'better_than_current_addresses':sum(d['std_db']<old_by[d['address']] for d in p['devices']),'better_than_median9_addresses':sum(d['std_db']<m9_by[d['address']] for d in p['devices']),'addresses':p['addresses'],'passes_candidate_gate':reduction>=15 and p['median_abs_relative_shift_db']<=3 and delay is not None and delay<=freeze['latency_budgets_s'][profile],'further_reduction_gate':extra>=10}
        result={**common,'role':'prospective_stationary_holdout','freeze_sha256':metrics.digest(args.freeze),'selected':selected,'results':results,'verdicts':verdicts}
        args.out.mkdir(parents=True)
    (args.out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'selected':result['selected'],'summary':{n:{'std':r.get('mean_run_median_std_db',r.get('physical',{}).get('median_std_db')),'delay':r['synthetic']['clean_step_max_delay_s']} for n,r in result['results'].items()},'verdicts':result.get('verdicts')},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
