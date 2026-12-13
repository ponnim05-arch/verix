"""Seeded fault injection (TRD 15.2, FR-EVAL-2).

Every fault is deterministic for a given (image, fault, params, seed) and returns a `FaultRecord` `{fault, params, seed}`
that is stored as ground truth next to the case. Unperturbed cases are kept by the evaluation harness for false-alarm analysis.
"""
from app.faults.catalog import FAULTS, SEVERITIES, FaultRecord, apply_fault, apply_image_fault, rasterise_pdf, severity_params
from app.faults.chaos import ToolChaos, ToolTimeoutError

__all__ = ["FAULTS", "SEVERITIES", "FaultRecord", "ToolChaos", "ToolTimeoutError", "apply_fault", "apply_image_fault", "rasterise_pdf", "severity_params"]
