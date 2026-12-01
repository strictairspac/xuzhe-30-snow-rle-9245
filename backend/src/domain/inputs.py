from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


Code = Annotated[str, Field(min_length=1, max_length=16, pattern=r"^[A-Z0-9][A-Z0-9_-]*$")]
Band = Literal["clear", "groove", "ridge", "soft"]


class StrictRecord(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class Reading(StrictRecord):
    surface: Band
    pass_code: Code
    depth_um: int = Field(ge=0, le=10_000)


class Sweep(StrictRecord):
    line_id: Code
    sample_pitch_mm: int = Field(ge=5, le=100)
    readings: list[Reading] = Field(min_length=1, max_length=1024)


class Inspection(StrictRecord):
    surfaces: list[Band] = Field(min_length=1, max_length=4)
    minimum_depth_um: int = Field(ge=0, le=10_000)
    first_sample: int = Field(ge=0, le=1023)
    past_last_sample: int = Field(ge=1, le=1024)
    service_samples: int = Field(ge=1, le=1024)

    @model_validator(mode="after")
    def valid_window(self) -> "Inspection":
        if self.first_sample >= self.past_last_sample:
            raise ValueError("检测窗口结束位置必须在开始位置之后")
        if len(set(self.surfaces)) != len(self.surfaces):
            raise ValueError("冰面状况筛选不可重复")
        return self


class Payload(StrictRecord):
    sweeps: list[Sweep] = Field(min_length=1, max_length=8)
    inspection: Inspection

    @model_validator(mode="after")
    def unique_line_ids(self) -> "Payload":
        if len({sweep.line_id for sweep in self.sweeps}) != len(self.sweeps):
            raise ValueError("测线编号必须唯一")
        return self
