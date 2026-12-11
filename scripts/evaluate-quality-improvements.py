"""Replay single-factor quality candidates, or freeze a future validation protocol."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from ble_inventory.quality_experiments import run_experiments, freeze_protocol

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest',type=Path)
    p.add_argument('--output-dir',type=Path)
    p.add_argument('--receipt',type=Path)
    p.add_argument('--freeze',action='store_true')
    p.add_argument('--save-states',action='store_true')
    a=p.parse_args()
    if a.freeze:
        if a.receipt is None:p.error('--freeze needs --receipt')
        r=freeze_protocol(a.manifest,a.receipt);print(json.dumps({'frozen_at':r['frozen_at'],'protocol_sha256':r['protocol_sha256']}))
    else:
        if a.output_dir is None:p.error('--output-dir is required')
        r=run_experiments(a.manifest,a.output_dir,a.receipt,a.save_states)
        print(json.dumps({'phase':r['phase'],'runs':len(r['runs']),'profiles':len(r['profiles']),'output':str(a.output_dir)}))

if __name__=='__main__':main()
