"""Protocol-fault and lifecycle regressions found during the 2026-12-14 audit."""
import asyncio,json
import pytest
from ble_inventory.serial_input import SerialSource,decode_frame
from test_serial_input import frame

@pytest.mark.parametrize('value',[None,[],False,'not an object',
    {**frame(),'events':[None]}, {**frame(),'events':[[]]},
    {**frame(),'events':[{**frame()['events'][0],'rssi_dbm':10**1000}]},
    {**frame(),'capabilities':None}])
def test_invalid_json_types_are_rejected_as_protocol_errors(value):
    with pytest.raises(ValueError):decode_frame(value,1,1000,.05)

class Device:
    def __init__(self,bad=False):self.bad=bad
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def reset_input_buffer(self):pass
    def write(self,data):self.request=int(data.decode().split()[1])
    def read_until(self,*args):
        return b'[]\n' if self.bad else (json.dumps(frame(self.request))+'\n').encode()

async def wait_batch(source):
    for _ in range(60):
        value=source.sample()
        if value is not None:return value
        await asyncio.sleep(.05)
    raise AssertionError(f'No batch; thread alive={source._thread.is_alive()}, error={source.error}')

def test_malformed_frame_reconnects_and_does_not_kill_reader(config,tmp_path):
    attempts=[]
    def factory(*args,**kwargs):attempts.append(1);return Device(bad=len(attempts)==1)
    async def scenario():
        source=SerialSource(config,'fake',tmp_path/'raw.jsonl',factory)
        await source.start()
        try:
            value=await wait_batch(source)
            assert value['observations'][0]['device_id']=='A01'
            assert source._thread.is_alive() and len(attempts)>=2
        finally:await source.stop()
    asyncio.run(scenario())

def test_unexpected_reader_failure_is_visible_and_can_restart(config,tmp_path):
    def broken_factory(*args,**kwargs):
        raise RuntimeError('injected USB driver failure')
    async def scenario():
        source=SerialSource(config,'fake',tmp_path/'raw.jsonl',broken_factory)
        await source.start()
        try:
            for _ in range(60):
                if not source._thread.is_alive():break
                await asyncio.sleep(.05)
            assert not source._thread.is_alive()
            assert 'reader stopped: RuntimeError' in source.error
            assert source.sample() is None and source.environment_sample()==[]
            source.serial_factory=lambda *a,**kw:Device()
            await source.start()
            await wait_batch(source)
            assert source.error==''
        finally:await source.stop()
    asyncio.run(scenario())

def test_start_is_single_owner_and_stopped_source_can_restart(config,tmp_path):
    async def scenario():
        source=SerialSource(config,'fake',tmp_path/'raw.jsonl',lambda *a,**kw:Device())
        await source.start()
        try:
            await wait_batch(source)
            with pytest.raises(RuntimeError):await source.start()
        finally:await source.stop()
        assert source.sample() is None
        await source.start()
        try:
            value=await wait_batch(source)
            assert value['source']=='physical' and source._thread.is_alive()
        finally:await source.stop()
    asyncio.run(scenario())
