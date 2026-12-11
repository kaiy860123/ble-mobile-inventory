import copy
import json
import math
import numpy as np
import pytest
from ble_inventory.gnss_target import SimulationRecorder, pair_pose, solve_target, run_recording


def samples():
    # Independently generated 3D Euclidean distances, varying scanner altitude.
    point=np.array([3.,4.,.5])
    poses=np.array([[0,0,5],[8,0,6],[8,8,7],[0,8,6],[2,0,5],[8,4,7],[4,8,6],[0,4,5]],float)
    return [{'t_s':float(i),'xyz':q,'distance_m':math.dist(q,point),'sigma_range_m':.5,'sigma_gnss_m':0.} for i,q in enumerate(poses)]


@pytest.mark.parametrize('robust,weighted',[(False,False),(True,False),(True,True)])
def test_known_height_3d_solve_without_anchors(robust,weighted):
    r=solve_target(samples(),.5,robust=robust,weighted=weighted)
    assert r['x_m']==pytest.approx(3,abs=1e-5)
    assert r['y_m']==pytest.approx(4,abs=1e-5)
    assert r['residual_rms_m']<1e-5


def test_collinear_and_insufficient_rejected():
    with pytest.raises(ValueError,match='6 spatial'):solve_target(samples()[:5],.5)
    s=samples()
    for i,row in enumerate(s):row['xyz']=np.array([i,0,5.])
    with pytest.raises(ValueError,match='Collinear'):solve_target(s,.5)


def test_interpolation_brackets_and_never_bridges_invalid_fix():
    p=[{'xyz':np.array([0.,0,4]),'fix':True,'sigma_m':1.},
       {'xyz':np.array([2.,4,6]),'fix':True,'sigma_m':2.}]
    xyz,sigma,wait=pair_pose(p,[10.,11.],10.25,1.)
    assert xyz==pytest.approx([.5,1,4.5]);assert sigma==2;assert wait==.75
    for t in (9.,12.):
        with pytest.raises(ValueError,match='bracketing'):pair_pose(p,[10.,11.],t,1.)
    p[1]['fix']=False
    with pytest.raises(ValueError,match='invalid'):pair_pose(p,[10.,11.],10.5,1.)
    p[1]['fix']=True
    with pytest.raises(ValueError,match='gap'):pair_pose(p,[10.,11.],10.5,.2)


def model():
    return {'targets':{'T01':{'height_m':.5,'p1m_dbm':-59,'path_loss_n':2,'rssi_sigma_db':2}},'algorithm':'baseline'}


def test_record_to_output_end_to_end_and_truth_rejection(tmp_path):
    raw=tmp_path/'raw';out=tmp_path/'out'
    with SimulationRecorder(raw,origin='synthetic',position_kind='ideal_reference') as rec:
        for row in samples():
            t=row['t_s'];rec.gnss(t,*row['xyz'],fix=True,sigma_m=0.)
            rec.ble(t,'T01',-59-20*math.log10(row['distance_m']))
    before=(raw/'ble.csv').read_bytes()
    result=run_recording(raw,model(),out)
    assert result['inventoried']==1
    assert result['final']['T01']['quality']=='valid'
    assert result['final']['T01']['position']['x_m']==pytest.approx(3,abs=1e-5)
    assert result['final']['T01']['position']['y_m']==pytest.approx(4,abs=1e-5)
    assert (raw/'ble.csv').read_bytes()==before
    bad=copy.deepcopy(model());bad['targets']['T01']['position']=[3,4]
    with pytest.raises(ValueError,match='not true XY'):run_recording(raw,bad,tmp_path/'bad')
    with pytest.raises(ValueError,match='new'):run_recording(raw,model(),out)


def test_inventory_survives_invalid_gnss(tmp_path):
    raw=tmp_path/'raw'
    with SimulationRecorder(raw,origin='synthetic') as rec:
        rec.gnss(0,0,0,5,fix=False,sigma_m=3)
        rec.ble(0,'T01',-70)
    r=run_recording(raw,model(),tmp_path/'out')
    assert r['inventoried']==1 and r['final']['T01']['position'] is None
    assert r['final']['T01']['quality']=='insufficient'


def test_negative_uncertainty_is_rejected():
    rows=samples();rows[0]['sigma_gnss_m']=-1
    with pytest.raises(ValueError,match='nonnegative'):solve_target(rows,.5,weighted=True)
