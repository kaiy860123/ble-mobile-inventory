"""Generate explicitly synthetic, empirical-noise-informed quality fault scenarios."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from ble_inventory.config import load_config
from ble_inventory.quality_simulation import build_stress_suite

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('calibration_csv',type=Path)
p.add_argument('--base-config',type=Path,default=Path('config/site.example.json'))
p.add_argument('--output-dir',type=Path,required=True)
p.add_argument('--seeds',default='11,29,47')
p.add_argument('--frames',type=int,default=64)
a=p.parse_args()
m=build_stress_suite(a.calibration_csv,load_config(a.base_config),a.output_dir,
                     tuple(int(s) for s in a.seeds.split(',')),a.frames)
print(json.dumps({'manifest':str(m),'scope':'data-informed synthetic stress, not physical or Gazebo'}))
