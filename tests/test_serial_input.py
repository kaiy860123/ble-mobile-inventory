import asyncio
import json
import struct
import time
import pytest
from aiohttp.test_utils import TestClient, TestServer
from ble_inventory.serial_input import SerialSource, decode_frame
from ble_inventory.server import create_app


def frame(request=1):
    raw=b'\xff\xff'+struct.pack('<2sBBHbH',b'BI',1,1,1,-59,0)
    return {'protocol':'xiao-scan-v1','request':request,'boot':123,'uptime_us':3_000_000,
            'dropped':0,'events':[{'age_us':100_000,'rssi_dbm':-73,'manufacturer_hex':raw.hex()}]}


def test_decoding_and_age_filter():
    f=frame();f['events'].append({**f['events'][0],'age_us':2_000_000,'rssi_dbm':-100})
    timestamp,obs=decode_frame(f,1,1000,0.1)
    assert timestamp==1000.05 and obs==[{'device_id':'A01','rssi_dbm':-73,'rssi_at_1m_dbm':-59}]


@pytest.mark.parametrize('mutation',[
    lambda f:f.update(request=2),lambda f:f.update(protocol='wrong'),
    lambda f:f.update(boot=-1),lambda f:f.update(events=[{}]),
    lambda f:f['events'][0].update(rssi_dbm=float('nan')),
    lambda f:f['events'][0].update(rssi_dbm=True),
    lambda f:f['events'][0].update(age_us=-1),
    lambda f:f['events'][0].update(manufacturer_hex='zz'),
    lambda f:f.update(events=[f['events'][0]]*129),
])
def test_malformed_frames(mutation):
    f=frame();mutation(f)
    with pytest.raises((ValueError,KeyError)):decode_frame(f,1,1000,0.1)


def test_late_response_rejected():
    with pytest.raises(ValueError):decode_frame(frame(),1,1000,0.3)


def test_worker_raw_recording_reconnect_and_freshness(config,tmp_path):
    class Device:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def reset_input_buffer(self):pass
        def write(self,data):self.request=int(data.decode().split()[1])
        def read_until(self,*args):return (json.dumps(frame(self.request))+'\n').encode()
    attempts=[]
    def factory(*args,**kwargs):
        attempts.append(1)
        if len(attempts)==1:raise OSError('unplugged')
        return Device()
    async def scenario():
        path=tmp_path/'raw.jsonl';source=SerialSource(config,'fake',path,factory)
        await source.start()
        try:
            for _ in range(40):
                if not source.error:break
                await asyncio.sleep(.05)
            batch=source.sample()
            assert batch['source']=='physical' and batch['observations'][0]['device_id']=='A01'
            assert source.sample() is None
            with source._lock:source._pending=(1,[],time.monotonic()-2)
            assert source.sample() is None
        finally:await source.stop()
        assert len(attempts)>=2 and not source._thread.is_alive()
        assert json.loads(path.read_text().splitlines()[0])['rtt_s']<=.25
    asyncio.run(scenario())


def test_serial_server_physical_and_restart(config,tmp_path,monkeypatch):
    import ble_inventory.server as server
    class FakeSource:
        def __init__(self,config,*args):self.config=config;self.error='';self.sequence=0
        async def start(self):pass
        async def stop(self):pass
        def clear(self):pass
        def sample(self):
            self.sequence+=1
            return dict(schema_version='1.0',source='physical',scanner_id=self.config['scanner_id'],
                        timestamp=time.time(),sequence=self.sequence,observations=[{'device_id':'T01','rssi_dbm':-70}])
    monkeypatch.setattr(server,'SerialSource',FakeSource)
    async def scenario():
        async with TestClient(TestServer(create_app(config,tmp_path,'serial',serial_port='fake'))) as client:
            await asyncio.sleep(.03)
            state=await (await client.get('/api/state')).json()
            assert state['source']=='physical' and state['input_mode']=='serial' and state['counts']['inventoried']==1
            boot=await (await client.get('/api/bootstrap')).json()
            state=await (await client.post('/api/control',json={'action':'start'},headers={'X-Control-Token':boot['control_token']})).json()
            assert state['source']=='physical'
            assert (await client.post('/api/observations',json={})).status==409
    asyncio.run(scenario())
def test_ambient_decoding_uses_salted_ids_and_never_in_project_batch():
    from ble_inventory.serial_input import decode_frame,decode_environment
    frame={'protocol':'xiao-scan-v1','request':1,'boot':1,'uptime_us':2000000,'dropped':0,
           'capabilities':['ambient-v1'],'events':[{'age_us':100,'rssi_dbm':-70,'manufacturer_hex':'','address':'AA:BB:CC:DD:EE:FF'}]}
    stamp,obs=decode_frame(frame,1,1000,.1)
    assert obs==[]
    a=decode_environment(frame,stamp,b'salt1');b=decode_environment(frame,stamp,b'salt2')
    assert len(a)==1 and a[0]['id'].startswith('BLE_') and a[0]['id']!=b[0]['id']
    assert 'AA:' not in str(a) and a[0]['timestamp']<stamp


def test_private_identity_salt_persists_across_restarts(tmp_path):
    from ble_inventory.serial_input import identity_salt,decode_environment
    path=tmp_path/'private/salt.bin';a=identity_salt(path);b=identity_salt(path)
    assert len(a)==32 and a==b
    frame={'events':[{'address':'AA:BB:CC:DD:EE:FF','age_us':0,'rssi_dbm':-60}]}
    assert decode_environment(frame,1000,a)==decode_environment(frame,1000,b)
    path.write_bytes(b'bad')
    with pytest.raises(ValueError,match='salt'):identity_salt(path)
