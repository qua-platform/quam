import pytest

from quam.components.ports import (
    LFFEMAnalogInputPort,
    LFFEMAnalogOutputPort,
    LFLN08FEMAnalogInputPort,
    LFLN08FEMAnalogOutputPort,
)


def test_lf_ln08_analog_output_port_config():
    port = LFLN08FEMAnalogOutputPort("con1", 5, 2, offset=0.9, delay=10)
    assert isinstance(port, LFFEMAnalogOutputPort)
    assert port.fem_type == "LF-LN08"

    assert port.to_dict(include_defaults=False) == {
        "__class__": "quam.components.ports.analog_outputs.LFLN08FEMAnalogOutputPort",
        "controller_id": "con1",
        "fem_id": 5,
        "port_id": 2,
        "offset": 0.9,
        "delay": 10,
    }

    cfg = {"controllers": {}}
    port.apply_to_config(cfg)
    assert cfg == {
        "controllers": {
            "con1": {
                "fems": {
                    5: {
                        "type": "LF-LN08",
                        "analog_outputs": {
                            2: {
                                "delay": 10,
                                "shareable": False,
                                "offset": 0.9,
                                "sampling_rate": 1e9,
                                "upsampling_mode": "mw",
                            }
                        },
                    }
                }
            }
        }
    }


def test_lf_ln08_analog_output_port_keeps_lf_fem_filters():
    port = LFLN08FEMAnalogOutputPort(
        "con1",
        5,
        1,
        sampling_rate=2e9,
        exponential_filter=[(0.1, 200.0)],
        high_pass_filter=1e4,
        feedforward_filter=[1.0, 0.1],
    )
    assert port.get_port_properties() == {
        "delay": 0,
        "shareable": False,
        "sampling_rate": 2e9,
        "filter": {
            "feedforward": [1.0, 0.1],
            "exponential": [(0.1, 200.0)],
            "high_pass": 1e4,
        },
    }


def test_lf_ln08_analog_output_port_rejects_output_mode():
    port = LFLN08FEMAnalogOutputPort("con1", 5, 1, output_mode="amplified")
    with pytest.raises(ValueError, match="output_mode"):
        port.get_port_properties()


def test_lf_ln08_analog_input_port_config():
    port = LFLN08FEMAnalogInputPort("con1", 5, 1)
    assert isinstance(port, LFFEMAnalogInputPort)

    cfg = {"controllers": {}}
    port.apply_to_config(cfg)
    assert cfg["controllers"]["con1"]["fems"][5] == {
        "type": "LF-LN08",
        "analog_inputs": {1: {"gain_db": 0, "shareable": False, "sampling_rate": 1e9}},
    }


def test_lf_ln08_and_lf_ports_on_same_fem_conflict():
    cfg = {"controllers": {}}
    LFLN08FEMAnalogOutputPort("con1", 5, 1).apply_to_config(cfg)
    with pytest.raises(ValueError, match="not of type LF"):
        LFFEMAnalogOutputPort("con1", 5, 2).apply_to_config(cfg)
