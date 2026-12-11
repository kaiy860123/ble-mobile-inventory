"""Generate a labelled mathematical wiring test, never a Gazebo result."""
import argparse
import json
import math
from pathlib import Path
from ble_inventory.gnss_target import SimulationRecorder

def main():
    p=argparse.ArgumentParser();p.add_argument('output');args=p.parse_args()
    root=Path(args.output);root.mkdir(parents=True,exist_ok=False)
    targets={'T01':(3.,4.,.5),'T02':(5.,3.,.5)}
    poses=[(0,0,5),(8,0,6),(8,8,7),(0,8,6),(2,0,5),(8,4,7),(4,8,6),(0,4,5)]
    with SimulationRecorder(root/'recording',origin='synthetic',position_kind='ideal_reference') as rec:
        for i,xyz in enumerate(poses):
            rec.gnss(float(i),*xyz,fix=True,sigma_m=0.)
            for key,truth in targets.items():
                rec.ble(float(i),key,-59-20*math.log10(math.dist(xyz,truth)))
    config={'targets':{key:{'height_m':.5,'p1m_dbm':-59,'path_loss_n':2,'rssi_sigma_db':2} for key in targets},'algorithm':'baseline',
            'max_pose_gap_s':1.,'min_baseline_m':1.5,'max_residual_m':2.5,'spatial_step_m':.15,'window_s':120}
    (root/'config.json').write_text(json.dumps(config,indent=2),encoding='utf-8')
    (root/'truth.json').write_text(json.dumps({k:{'x_m':v[0],'y_m':v[1]} for k,v in targets.items()},indent=2),encoding='utf-8')
    print(json.dumps({'origin':'synthetic','output':str(root),'note':'Ideal mathematical wiring test, not Gazebo or physical data.'}))

if __name__=='__main__':main()
