"""Causal 1 Hz replay benchmark. Physical stability is not location accuracy."""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import statistics
import time
import numpy as np
from ble_inventory.rssi_denoising import CausalRssiFilter, candidate_configs


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def streams(raw, start, end, aggregation="last"):
    bins = defaultdict(lambda: defaultdict(list))
    for event in raw['events']:
        t = event['t']
        if start <= t < end:
            bins[event['address']][int(t)].append(float(event['rssi']))
    result = {}
    for addr, values in bins.items():
        if len(values) < 60 or len(values)/(end-start) < .7:
            continue
        result[addr] = [(float(k+1), v[-1] if aggregation == 'last' else float(statistics.median(v))) for k,v in sorted(values.items())]
    return result


def replay(config, samples):
    filt=CausalRssiFilter(**config)
    return np.array([filt.add(float(t),float(x)) for t,x in samples])


def physical(config, data):
    rows=[]
    for addr,samples in data.items():
        ts=np.array([v[0] for v in samples]); x=np.array([v[1] for v in samples])
        y=replay(config,samples)
        use=ts>=ts[0]+10
        x,y=x[use],y[use]
        rows.append({'address':addr,'n':len(y),'std_db':float(np.std(y,ddof=1)), 'p90_width_db':float(np.percentile(y,95)-np.percentile(y,5)), 'jump_p95_db':float(np.percentile(np.abs(np.diff(y)),95)), 'relative_median_shift_db':float(np.median(y)-np.median(x))})
    if not rows:
        raise ValueError('No addresses meet the preregistered coverage rule')
    return {'addresses':len(rows), 'median_std_db':statistics.median(r['std_db'] for r in rows), 'median_p90_width_db':statistics.median(r['p90_width_db'] for r in rows), 'median_jump_p95_db':statistics.median(r['jump_p95_db'] for r in rows), 'median_abs_relative_shift_db':statistics.median(abs(r['relative_median_shift_db']) for r in rows), 'devices':rows}


def dynamic(config):
    rows=[]
    for sign in (-1,1):
        for shape in ('step','ramp'):
            t=np.arange(120,dtype=float)
            truth=-65+sign*12*(t>=30) if shape=='step' else -65+sign*12*np.clip((t-30)/60,0,1)
            for noisy in (False,True):
                rng=np.random.default_rng(5047)
                noise=rng.normal(0,4,len(t)) if noisy else np.zeros(len(t))
                if noisy:
                    noise-=15*(rng.random(len(t))<.08)
                x=truth+noise
                y=replay(config,list(zip(t,x)))
                delay=None
                if shape=='step':
                    for i in range(30,len(t)-2):
                        if np.all(np.abs(y[i:i+3]-truth[-1])<=2):
                            delay=float(t[i]-30);break
                rows.append({'kind':'synthetic','shape':shape,'direction':sign,'noisy':noisy,'rmse_db':float(np.sqrt(np.mean((y[10:]-truth[10:])**2))), 'settling_delay_s':delay})
    delays=[r['settling_delay_s'] for r in rows if r['shape']=='step' and not r['noisy']]
    return {'clean_step_max_delay_s':max(delays) if all(v is not None for v in delays) else None, 'median_noisy_rmse_db':statistics.median(r['rmse_db'] for r in rows if r['noisy']), 'scenarios':rows}


def snapshot():
    paths=['src/ble_inventory/rssi_denoising.py','scripts/benchmark-rssi-filters.py','docs/testing/rssi-denoising.md']
    return {p:digest(p) for p in paths}


def write_report(out, result, validation=False):
    lines=['# RSSI 濾波實驗結果', '', '實機RSSI穩定性與合成動態分開評估；無定位真值，不宣稱定位精度改善。', '', '|方法|合格位址|std中位數dB|中央90%寬dB|相對中位數偏移絕對值dB|無噪階躍延遲s|', '|---|---:|---:|---:|---:|---:|']
    data=result['results']
    for name,row in data.items():
        p=row['physical'] if validation else row['development']
        lines.append(f"|{name}|{p['addresses']}|{p['median_std_db']:.3f}|{p['median_p90_width_db']:.3f}|{p['median_abs_relative_shift_db']:.3f}|{row['synthetic']['clean_step_max_delay_s']}|")
    if validation:
        lines += ['', f"凍結候選：{result['selected']}；相對現行std中位數改善{result['improvement_vs_current_pct']:.2f}%；預定候選門檻通過：{result['passes_candidate_gate']}。", '未通過時保留此結論，不重新選參。通過也僅作靜止RSSI候選，非實機動態定位驗收。']
    else:
        lines += ['', f"凍結候選：{result['selected']}；選參僅使用development_replay前120秒與合成動態門檻，後60秒僅另列診斷，詳JSON。", '每秒中位數前處理消融與主排名分開，詳JSON。']
    lines += ['', '完整參數／每位址／合成情境／來源雜湊見同目錄JSON；協議見docs/testing/rssi-denoising.md。', '']
    (out/'report.md').write_text('\n'.join(lines),encoding='utf-8')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['select','validate'])
    p.add_argument('--raw',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--freeze',type=Path)
    args=p.parse_args()
    if args.out.exists():
        raise ValueError('Output directory already exists; preserve previous evidence')
    raw=json.loads(args.raw.read_text(encoding='utf-8'))
    if raw['duration_seconds']<179:
        raise ValueError('Requires complete 180-second recording')
    stamp=datetime.now(timezone.utc).isoformat()
    common={'created_at_utc':stamp,'raw_sha256':digest(args.raw),'code_hashes':snapshot(),'numpy':np.__version__}
    if args.action=='select':
        dev=streams(raw,0,120);diag=streams(raw,120,180)
        results={}
        for name,config in candidate_configs().items():
            results[name]={'config':config,'development':physical(config,dev),'temporal_diagnostic':physical(config,diag),'synthetic':dynamic(config)}
        passing=[name for name,row in results.items() if name not in ('raw','current_m3_a065') and row['synthetic']['clean_step_max_delay_s'] is not None and row['synthetic']['clean_step_max_delay_s']<=5 and row['development']['median_abs_relative_shift_db']<=3]
        if not passing:
            raise ValueError('No candidate passes preregistered gates')
        selected=min(passing,key=lambda name:(results[name]['development']['median_std_db'], results[name]['synthetic']['median_noisy_rmse_db']))
        ablation={name:physical(results[name]['config'],streams(raw,0,120,'median')) for name in ('raw','current_m3_a065',selected)}
        result={**common,'dataset_role':'development_replay','selected':selected,'passing':passing,'results':results,'median_aggregation_ablation':ablation}
        freeze={**common,'frozen_at_utc':stamp,'selected':selected,'config':results[selected]['config'],'status':'frozen_before_new_recording','candidate_gate':{'std_improvement_vs_current_pct':15,'median_abs_relative_shift_db_max':3,'clean_step_max_delay_s':5}}
        args.out.mkdir(parents=True)
        (args.out/'freeze.json').write_text(json.dumps(freeze,ensure_ascii=False,indent=2),encoding='utf-8')
    else:
        if args.freeze is None:
            raise ValueError('--freeze required')
        freeze=json.loads(args.freeze.read_text(encoding='utf-8'))
        if freeze['code_hashes']!=snapshot():
            raise ValueError('Code/protocol changed since freeze')
        if datetime.fromisoformat(raw['started_at_utc'])<=datetime.fromisoformat(freeze['frozen_at_utc']):
            raise ValueError('Recording must start after parameter freeze')
        selected=freeze['selected'];configs={'raw':{'method':'raw'},'current_m3_a065':candidate_configs()['current_m3_a065'],selected:freeze['config']}
        data=streams(raw,0,180)
        results={name:{'config':c,'physical':physical(c,data),'synthetic':dynamic(c)} for name,c in configs.items()}
        baseline=results['current_m3_a065']['physical']['median_std_db'];chosen=results[selected]
        improvement=100*(1-chosen['physical']['median_std_db']/baseline)
        delay=chosen['synthetic']['clean_step_max_delay_s']
        result={**common,'dataset_role':'prospective_stationary_holdout','freeze_sha256':digest(args.freeze),'selected':selected,'results':results,'improvement_vs_current_pct':improvement,'passes_candidate_gate':improvement>=15 and chosen['physical']['median_abs_relative_shift_db']<=3 and delay is not None and delay<=5}
        args.out.mkdir(parents=True)
    (args.out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    write_report(args.out,result,args.action=='validate')
    print(json.dumps({'selected':result['selected'],'summary':{k: {m:v for m,v in (r['physical'] if args.action=='validate' else r['development']).items() if m!='devices'} for k,r in result['results'].items()},'passes_candidate_gate':result.get('passes_candidate_gate')},ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
