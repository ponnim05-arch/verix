"""The fault catalogue: pure functions over images (F1) and PDFs (F2)."""
from __future__ import annotations

import io
import math
from collections.abc import Callable
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
import pymupdf
from PIL import Image, ImageEnhance, ImageFilter

SEVERITIES = ("low", "medium", "high")


@dataclass(frozen=True)
class FaultRecord:
    fault: str
    params: dict[str, Any]
    seed: int
    category: str  # F1 image degradation, F2 text-layer removal, F4 tool chaos

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _blur(im: Image.Image, rng: np.random.Generator, sigma: float = 3.5) -> Image.Image:
    return im.filter(ImageFilter.GaussianBlur(radius=sigma))


def _motion_blur(im: Image.Image, rng: np.random.Generator, length: int = 15, angle: float | None = None) -> Image.Image:
    import cv2
    ang = float(rng.uniform(0, 180)) if angle is None else float(angle)
    k = np.zeros((length, length), dtype=np.float32)
    k[length // 2, :] = 1.0
    rot = cv2.getRotationMatrix2D((length / 2 - 0.5, length / 2 - 0.5), ang, 1.0)
    warped = cv2.warpAffine(k, rot, (length, length))
    kernel = (warped / max(float(warped.sum()), 1e-6)).astype(np.float32)
    return Image.fromarray(cv2.filter2D(np.asarray(im.convert("RGB")), -1, kernel))


def _jpeg(im: Image.Image, rng: np.random.Generator, quality: int = 10) -> Image.Image:
    buf = io.BytesIO()
    im.convert("RGB").save(buf, "JPEG", quality=int(quality))
    return Image.open(io.BytesIO(buf.getvalue())).convert("RGB")


def _downscale(im: Image.Image, rng: np.random.Generator, factor: float = 0.35) -> Image.Image:
    """Lose resolution, then return to the original canvas so positions stay comparable (the information is what is lost)."""
    w, h = im.size
    small = im.resize((max(1, int(w * factor)), max(1, int(h * factor))), Image.Resampling.BILINEAR)
    return small.resize((w, h), Image.Resampling.BILINEAR)


def _rotate(im: Image.Image, rng: np.random.Generator, degrees: float = 5.0) -> Image.Image:
    sign = 1.0 if rng.random() < 0.5 else -1.0
    return im.rotate(sign * degrees, resample=Image.Resampling.BICUBIC, fillcolor=(255, 255, 255))


def _low_contrast(im: Image.Image, rng: np.random.Generator, factor: float = 0.4) -> Image.Image:
    return ImageEnhance.Contrast(im.convert("RGB")).enhance(factor)


def _noise(im: Image.Image, rng: np.random.Generator, sigma: float = 40.0) -> Image.Image:
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    a += rng.normal(0.0, sigma, a.shape).astype(np.float32)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def _occlusion(im: Image.Image, rng: np.random.Generator, fraction: float = 0.04, region: list[float] | None = None) -> Image.Image:
    """Black out `fraction` of the page, or a normalised `region` [x0, y0, x1, y1] when one is given."""
    a = np.asarray(im.convert("RGB")).copy()
    h, w = a.shape[:2]
    if region is not None:
        x0, y0, x1, y1 = (int(region[0] * w), int(region[1] * h), int(region[2] * w), int(region[3] * h))
    else:
        side = math.sqrt(fraction * w * h)
        x0, y0 = int(rng.uniform(0, max(1, w - side))), int(rng.uniform(0, max(1, h - side)))
        x1, y1 = int(x0 + side), int(y0 + side)
    a[max(0, y0):min(h, y1), max(0, x0):min(w, x1)] = 0
    out = Image.fromarray(a)
    return out


@dataclass(frozen=True)
class Fault:
    category: str
    fn: Callable[..., Image.Image]
    grid: dict[str, dict[str, Any]]  # severity -> params


FAULTS: dict[str, Fault] = {
    "blur": Fault("F1", _blur, {"low": {"sigma": 2.0}, "medium": {"sigma": 3.5}, "high": {"sigma": 5.0}}),
    "motion_blur": Fault("F1", _motion_blur, {"low": {"length": 9}, "medium": {"length": 17}, "high": {"length": 27}}),
    "jpeg": Fault("F1", _jpeg, {"low": {"quality": 30}, "medium": {"quality": 15}, "high": {"quality": 6}}),
    "downscale": Fault("F1", _downscale, {"low": {"factor": 0.5}, "medium": {"factor": 0.35}, "high": {"factor": 0.25}}),
    "rotation": Fault("F1", _rotate, {"low": {"degrees": 2.0}, "medium": {"degrees": 5.0}, "high": {"degrees": 10.0}}),
    "low_contrast": Fault("F1", _low_contrast, {"low": {"factor": 0.6}, "medium": {"factor": 0.4}, "high": {"factor": 0.25}}),
    "noise": Fault("F1", _noise, {"low": {"sigma": 20.0}, "medium": {"sigma": 40.0}, "high": {"sigma": 70.0}}),
    "occlusion": Fault("F1", _occlusion, {"low": {"fraction": 0.02}, "medium": {"fraction": 0.05}, "high": {"fraction": 0.1}}),
}


def severity_params(fault: str, severity: str) -> dict[str, Any]:
    if fault not in FAULTS:
        raise KeyError(f"Unknown fault: {fault}")
    if severity not in SEVERITIES:
        raise KeyError(f"Unknown severity: {severity}")
    return dict(FAULTS[fault].grid[severity])


def apply_image_fault(png: bytes, fault: str, *, seed: int, severity: str = "medium", params: dict[str, Any] | None = None) -> tuple[bytes, FaultRecord]:
    """Apply one seeded image fault. Explicit `params` override the severity grid. Returns PNG bytes and the ground-truth record."""
    spec = FAULTS.get(fault)
    if spec is None:
        raise KeyError(f"Unknown fault: {fault}")
    p = {**severity_params(fault, severity), **(params or {})}
    rng = np.random.default_rng(seed)
    with Image.open(io.BytesIO(png)) as src:
        out = spec.fn(src.convert("RGB"), rng, **p)
    buf = io.BytesIO()
    out.save(buf, "PNG")
    return buf.getvalue(), FaultRecord(fault, p, seed, spec.category)


def rasterise_pdf(pdf: bytes, *, seed: int = 0, dpi: int = 150) -> tuple[bytes, FaultRecord]:
    """F2: replace every page with its rendered image, which removes the text layer. Deterministic; `seed` is recorded for the log."""
    src = pymupdf.open(stream=pdf, filetype="pdf")
    out = pymupdf.open()
    for i in range(src.page_count):
        page = src.load_page(i)
        pix = page.get_pixmap(dpi=dpi)
        np_page = out.new_page(width=page.rect.width, height=page.rect.height)
        np_page.insert_image(np_page.rect, stream=pix.tobytes("png"))
    data = out.tobytes()
    src.close()
    out.close()
    return data, FaultRecord("rasterise_pdf", {"dpi": dpi}, seed, "F2")


def apply_fault(data: bytes, mime: str, fault: str, *, seed: int, severity: str = "medium", params: dict[str, Any] | None = None) -> tuple[bytes, str, FaultRecord]:
    """Apply a fault to an upload of either kind. Returns (bytes, mime, record). Image faults on a PDF are rejected; rasterise it first."""
    if fault == "rasterise_pdf":
        if mime != "application/pdf":
            raise ValueError("rasterise_pdf applies to PDF documents only.")
        out, rec = rasterise_pdf(data, seed=seed, dpi=int((params or {}).get("dpi", 150)))
        return out, "application/pdf", rec
    if mime == "application/pdf":
        raise ValueError("Image faults apply to image documents; use rasterise_pdf for a PDF.")
    out, rec = apply_image_fault(data, fault, seed=seed, severity=severity, params=params)
    return out, "image/png", rec
