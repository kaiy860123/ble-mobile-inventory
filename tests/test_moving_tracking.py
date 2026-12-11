import copy,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
import pytest
from ble_inventory.gazebo_replay import convert

ROOT=Path(__file__).resolve().parents[1]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
ref=load('moving_ref','examples/moving-target/reference_ekf.py')
sys.path.insert(0,str(ROOT/'examples/moving-target'))
example=load('moving_example','examples/moving-target/generate-example.py')

def test_cv_prediction_analytic_growth_and_epoch_export():
    x=np.array([1.,2.,.5,-.2]);p=np.eye(4)
    xp,pp=ref.cv_predict(x,p,2.,.3)
    np.testing.assert_allclose(xp,[2.,1.6,.5,-.2]);assert pp[0,0]==pytest.approx(5.8)
    assert pp[0,2]==pytest.approx(2.6);assert np.trace(pp)>np.trace(p)
    meta,rows=example.fixture();frames=convert(meta,rows)['frames'];a,b,c,d=frames
    assert b['devices'][0]['position']['x_m']>a['devices'][0]['position']['x_m']
    assert b['devices'][0]['uncertainty']['covariance_xy_m2'][0][0]>a['devices'][0]['uncertainty']['covariance_xy_m2'][0][0]
    assert b['devices'][0]['tracking']['last_update_at']==meta['start_utc_s']
    assert b['devices'][0]['position_at']==meta['start_utc_s']+2
    assert d['devices'][0]['tracking']['phase']=='lost' and d['devices'][0]['uncertainty'] is None
    assert d['devices'][0]['position_at']==c['devices'][0]['position_at']
    assert frames[-1]['counts']['inventoried']==1 and frames[-1]['counts']['expected']==2
    assert a['devices'][0]['position']['wgs84']['transform_id']=='example-rot25'

def test_rssi_jacobian_and_joseph_update_no_truth():
    x=np.array([12.,9.,.2,.1]);p=np.diag([9.,4.,1.,1.]);scanner=[1.,2.,15.]
    h,H,Js,Jz=ref.rssi_observation(x,scanner,1.45,-61.1,1.703)
    for i in range(2):
        dx=np.zeros(4);dx[i]=1e-5
        numeric=(ref.rssi_observation(x+dx,scanner,1.45,-61.1,1.703)[0]-ref.rssi_observation(x-dx,scanner,1.45,-61.1,1.703)[0])/2e-5
        assert H[i]==pytest.approx(numeric,abs=1e-8)
    params=dict(rssi_dbm=h+.5,scanner_xyz=scanner,scanner_cov_m2=np.diag([1.,1.,2.]),target_height_m=1.45,p1_dbm=-61.1,n=1.703,sigma_rssi_db=5.32)
    xn,pn,diag=ref.rssi_update(x,p,**params)
    assert diag['accepted'];assert np.linalg.eigvalsh(pn).min()>0;np.testing.assert_allclose(pn,pn.T)
    _,pbad,diag=ref.rssi_update(x,p,**{**params,'rssi_dbm':0.})
    assert not diag['accepted'];np.testing.assert_array_equal(pbad,p)

@pytest.mark.parametrize('case',['negative_time','epoch','frame','asym','singular','future_update','prediction_valid','expired','lost_region','truth','method','probability'])
def test_moving_contract_rejects_invalid_or_misleading_fields(case):
    meta,rows=example.fixture();r=rows[1]['targets'][0];u=r['uncertainty'];t=r['tracking']
    if case=='negative_time':t['last_update_t_s']=-1
    if case=='epoch':u['at_t_s']=0
    if case=='frame':u['frame_id']='NED'
    if case=='asym':u['covariance_xy_m2'][1][0]+=.5
    if case=='singular':u['covariance_xy_m2']=[[1,1],[1,1]]
    if case=='future_update':t['last_update_t_s']=3
    if case=='prediction_valid':r['quality']='valid'
    if case=='expired':t['prediction_horizon_s']=1
    if case=='lost_region':t['phase']='lost'
    if case=='truth':t['truth_x_m']=1
    if case=='method':t['model']='different';u['method']='different'
    if case=='probability':u['probability']=1
    with pytest.raises(ValueError):convert(meta,rows)

def test_example_cli_exports_valid_replay_and_preserves_old_directory(tmp_path):
    out=tmp_path/'example';command=[sys.executable,str(ROOT/'examples/moving-target/generate-example.py'),'--output',str(out)]
    subprocess.run(command,check=True,capture_output=True)
    replay=json.loads((out/'example-replay.json').read_text(encoding='utf-8'))
    assert replay['extensions']==['moving-target-uncertainty-v1'];assert len(replay['frames'])==4
    assert subprocess.run(command,capture_output=True).returncode!=0

def test_field_schema_matches_raw_and_canonical_examples():
    import jsonschema
    schema=json.loads((ROOT/'src/contracts/moving-target-extension.schema.json').read_text(encoding='utf-8'))
    meta,rows=example.fixture();replay=convert(meta,rows)
    for raw,frame in zip(rows,replay['frames']):
        for mode,row in [('raw',raw['targets'][0]),('replay',frame['devices'][0])]:
            jsonschema.validate({k:row[k] for k in ('tracking','uncertainty')},{'$ref':'#/$defs/target_extension_'+mode,'$defs':schema['$defs']})
