import pytest
from ble_inventory.rssi_cascade import RssiCascade,cascade_configs
from ble_inventory.rssi_denoising import CausalRssiFilter


@pytest.mark.parametrize('name',list(cascade_configs()))
def test_all_cascades_preserve_dc_and_reset_after_gap(name):
    f=RssiCascade(**cascade_configs()[name])
    assert [f.add(t,-65.) for t in range(20)]==pytest.approx([-65.]*20)
    assert f.add(31.,-40.)==-40.


def test_explicit_order_matches_hand_composition():
    config={'stages':[{'method':'median','window':3},{'method':'ema','alpha':.5}]}
    f=RssiCascade(**config)
    assert [f.add(t,x) for t,x in enumerate([-60.,-100.,-60.,-60.])]==pytest.approx([-60.,-70.,-65.,-62.5])


def test_hampel_ablation_spike_and_persistent_change():
    robust=RssiCascade(stages=[{'method':'raw'}],hampel_window=5)
    for t in range(5):assert robust.add(t,-60.)==-60.
    assert robust.add(5.,-100.)==-60.
    for t in range(6,16):y=robust.add(t,-80.)
    assert y==-80.


def test_invalid_input_is_transactional_for_every_stage():
    f=RssiCascade(stages=[{'method':'median','window':3},{'method':'ema'}],hampel_window=5)
    f.add(1.,-60.)
    for t,x in [(1.,-70.),(0.,-70.),(2.,float('nan')),(2.,-200.),(float('inf'),-60.)]:
        with pytest.raises(ValueError):f.add(t,x)
        assert f.last_t==1. and list(f.history)==[-60.]
        assert all(s.last_t==1. and s.state==-60. for s in f.filters)


def test_one_stage_matches_previous_candidate():
    a=RssiCascade(**cascade_configs()['previous_median9'])
    b=CausalRssiFilter(method='median',window=9)
    for t,x in [(0.,-60.),(1.,-80.),(3.,-70.),(20.,-40.)]:
        assert a.add(t,x)==b.add(t,x)


@pytest.mark.parametrize('kwargs',[{'stages':[]},{'stages':[{'method':'raw'}],'hampel_window':3},{'stages':[{'method':'raw'}],'max_gap_s':0}])
def test_invalid_cascade_parameters(kwargs):
    with pytest.raises(ValueError):RssiCascade(**kwargs)
