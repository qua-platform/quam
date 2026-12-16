from abc import ABC
from typing import Any, ClassVar, Dict, List, Literal, Optional, Tuple

from quam.components.ports.base_ports import BasePort, FEMPort, OPXPlusPort
from quam.core import quam_dataclass

__all__ = [
    "LFAnalogOutputPort",
    "OPXPlusAnalogOutputPort",
    "LFFEMAnalogOutputPort",
    "LFLN08FEMAnalogOutputPort",
    "MWFEMAnalogOutputPort",
]


@quam_dataclass
class LFAnalogOutputPort(BasePort, ABC):
    fem_type: ClassVar[str] = "LF"
    port_type: ClassVar[str] = "analog_output"

    offset: Optional[float] = None
    delay: int = 0
    crosstalk: Optional[Dict[int, float]] = None
    feedforward_filter: Optional[List[float]] = None
    feedback_filter: Optional[List[float]] = None
    shareable: bool = False

    def get_port_properties(self):
        port_properties = {
            "delay": self.delay,
            "shareable": self.shareable,
        }
        if self.crosstalk is not None:
            port_properties["crosstalk"] = dict(self.crosstalk)
        if self.feedforward_filter is not None:
            port_properties.setdefault("filter", {})["feedforward"] = list(
                self.feedforward_filter
            )
        if self.feedback_filter is not None:
            port_properties.setdefault("filter", {})["feedback"] = list(
                self.feedback_filter
            )
        if self.offset is not None:
            port_properties["offset"] = self.offset
        return port_properties


@quam_dataclass
class OPXPlusAnalogOutputPort(LFAnalogOutputPort, OPXPlusPort):
    sampling_rate: ClassVar[float] = 1e9
    pass


@quam_dataclass
class LFFEMAnalogOutputPort(LFAnalogOutputPort, FEMPort):
    fem_type: ClassVar[str] = "LF"
    sampling_rate: float = 1e9  # Either 1e9 or 2e9
    upsampling_mode: Literal["mw", "pulse"] = "mw"
    exponential_filter: Optional[List[Tuple[float, float]]] = None
    exponential_dc_gain: Optional[float] = None
    high_pass_filter: Optional[float] = None
    output_mode: Literal["direct", "amplified"] = "direct"

    def get_port_properties(self) -> Dict[str, Any]:
        port_properties = super().get_port_properties()

        if (
            self.exponential_filter is not None
            or self.high_pass_filter is not None
            or self.exponential_dc_gain is not None
        ):
            if self.feedback_filter is not None:
                raise ValueError(
                    "LFFEMAnalogOutputPort: Please only specify 'exponential_filter' / "
                    "'high_pass_filter' / 'exponential_dc_gain' if QOP >=3.3.0, or "
                    "'feedback_filter' if QOP < 3.3.0, not both"
                )

        if self.exponential_filter is not None:
            filter_properties = port_properties.setdefault("filter", {})
            filter_properties["exponential"] = list(self.exponential_filter)

        if self.exponential_dc_gain is not None:
            filter_properties = port_properties.setdefault("filter", {})
            filter_properties["exponential_dc_gain"] = self.exponential_dc_gain

        if self.high_pass_filter is not None:
            filter_properties = port_properties.setdefault("filter", {})
            filter_properties["high_pass"] = self.high_pass_filter

        port_properties["sampling_rate"] = self.sampling_rate
        if self.sampling_rate == 1e9:
            port_properties["upsampling_mode"] = self.upsampling_mode
        port_properties["output_mode"] = self.output_mode
        return port_properties


@quam_dataclass
class LFLN08FEMAnalogOutputPort(LFFEMAnalogOutputPort):
    """Analog output port of an OPX1000 LF-FEM+ LN08 (FEM type ``"LF-LN08"``).

    Configured like an LF-FEM analog output, except that the LF-LN08 has a single,
    fixed output mode: ``output_mode`` is not part of its QUA config, and setting it
    raises a config error. The ``output_mode`` field is therefore not sent to the
    config and must stay at its default. DC offsets and waveform samples are in volts
    within [-1, 1) (2 Vpp into 50 Ohm).

    Requires QOP >= 3.9 and qm-qua >= 1.5.0.
    """

    fem_type: ClassVar[str] = "LF-LN08"

    def get_port_properties(self) -> Dict[str, Any]:
        if self.output_mode != "direct":
            raise ValueError(
                f"LFLN08FEMAnalogOutputPort {self.port_tuple}: the LF-LN08 has a "
                "single fixed output mode, 'output_mode' cannot be set "
                f"(got '{self.output_mode}')"
            )
        port_properties = super().get_port_properties()
        port_properties.pop("output_mode", None)
        return port_properties


@quam_dataclass
class MWFEMAnalogOutputPort(FEMPort):
    fem_type: ClassVar[str] = "MW"
    port_type: ClassVar[str] = "analog_output"

    band: int
    upconverter_frequency: Optional[float] = None
    upconverters: Optional[Dict[int, Dict[str, float]]] = None
    delay: int = 0
    shareable: bool = False
    sampling_rate: float = 1e9  # Either 1e9 or 2e9
    full_scale_power_dbm: int = -11

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.upconverter_frequency is None and self.upconverters is None:
            raise ValueError(
                "MWAnalogOutputPort: Either upconverter_frequency or upconverters must "
                "be provided"
            )

    def get_port_properties(self) -> Dict[str, Any]:
        port_cfg: Dict[str, Any] = {
            "band": self.band,
            "delay": self.delay,
            "shareable": self.shareable,
            "sampling_rate": self.sampling_rate,
            "full_scale_power_dbm": self.full_scale_power_dbm,
        }
        if self.upconverter_frequency is not None:
            port_cfg["upconverter_frequency"] = self.upconverter_frequency
        if self.upconverters is not None:
            port_cfg["upconverters"] = {
                key: dict(val) for key, val in self.upconverters.items()
            }
        return port_cfg
