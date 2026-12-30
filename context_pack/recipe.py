"""Portable LabPack settings. No scripts, arbitrary paths or credentials."""
from typing import Literal
from pydantic import BaseModel, ConfigDict


class LabRecipe(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    format: Literal["contextpack/labpack-v1"]
    task: Literal["DSA-L04"]
    inputs: Literal["java+pdf+png"]
    access: Literal["read-samples+copy-to-ready"]
    conflicts: Literal["ask-before-replace"]
    naming: Literal["standard", "labelled"]
    report: Literal["revised", "original"]

    @property
    def destination(self):
        return "Ready/DEMO017_DSA_L04" + ("_Labelled" if self.naming == "labelled" else "")

    @property
    def roles(self):
        prefix = "Lab04_" if self.naming == "labelled" else ""
        return {".java": "Lab04.java", ".pdf": prefix + "report.pdf", ".png": prefix + "output.png"}
