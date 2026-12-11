import importlib.util
from pathlib import Path
import math
import pytest
from ble_inventory.rssi_denoising import CausalRssiFilter, candidate_configs
from ble_inventory.positioning import RssiFilter


def test_candidate_baseline_matches_current_on_nonuniform_times():
    old=RssiFilter(alpha=.65,window=3)
    new=CausalRssiFilter(**candidate_configs()['current_m3_a065'])
    for t,x in [(0,-60),(.5,-80),(2,-61),(5,-70),(6,-62)]:
        assert new.add(t,x)==pytest.approx(old.add(x))


@pytest.mark.parametrize('name',list(candidate_configs()))
def test_causal_prefix_constant_and_gap(name):
    config=candidate_configs()[name]
    f=CausalRssiFilter(**config)
    assert [f.add(t,-65) for t in range(20)]==pytest.approx([-65]*20)
    assert f.add(31,-45)==-45  # long gap resets immediately
    a=CausalRssiFilter(**config);b=CausalRssiFilter(**config)
    prefix=[-60,-80,-61,-62,-70]
    assert [a.add(t,x) for t,x in enumerate(prefix)]==[b.add(t,x) for t,x in enumerate(prefix)]


def test_elapsed_time_ema_hand_calculation():
    f=CausalRssiFilter(method='time_ema',window=1,tau_s=2)
    f.add(0,-60)
    assert f.add(2,-80)==pytest.approx(-60+(1-math.exp(-1))*(-20))


def test_kalman_hand_calculation():
    f=CausalRssiFilter(method='kalman',q=1,r=4)
    f.add(0,-60)
    assert f.add(1,-69)==pytest.approx(-65)  # K=(4+1)/(4+1+4)


def test_hampel_rejects_spike_but_recovers_persistent_change():
    f=CausalRssiFilter(method='hampel_ema',window=5,alpha=1)
    for t in range(6): f.add(t,-60)
    assert f.add(6,-100)==-60
    for t in range(7,17): y=f.add(t,-80)
    assert y==-80


def test_invalid_observation_does_not_mutate_filter():
    f=CausalRssiFilter()
    f.add(1,-60)
    for t,x in [(1,-70),(0,-70),(2,float('nan')),(float('inf'),-70),(2,-200),(2,True)]:
        with pytest.raises(ValueError):f.add(t,x)
        assert f.last_t==1 and f.state==-60


@pytest.mark.parametrize('kwargs',[{'window':0},{'window':True},{'alpha':0},{'q':0},{'r':-1},{'tau_s':float('nan')},{'method':'unknown'}])
def test_invalid_parameters(kwargs):
    with pytest.raises(ValueError):CausalRssiFilter(**kwargs)


def test_completed_bin_does_not_include_future_or_fill_gaps():
    spec=importlib.util.spec_from_file_location('rssi_benchmark',Path(__file__).parents[1]/'scripts/benchmark-rssi-filters.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    events=[{'address':'a','t':k+.9,'rssi':-60} for k in range(90) if k!=20]
    events.append({'address':'a','t':90.1,'rssi':-100})
    samples=mod.streams({'events':events},0,90)['a']
    assert all(x==-60 for _,x in samples)
    assert (21.,-60) not in samples
    assert samples[-1]==(90.,-60)
