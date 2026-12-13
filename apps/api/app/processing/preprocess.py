"""Image preprocessing for recovery action R1 (TRD 11.3): deskew, deblur, contrast, upscale. Pure functions over PNG bytes."""
from __future__ import annotations

import io

import cv2
import numpy as np
from PIL import Image


def _gray(png: bytes) -> np.ndarray:
    with Image.open(io.BytesIO(png)) as im:
        return np.asarray(im.convert("L"))


def _png(a: np.ndarray) -> bytes:
    b = io.BytesIO()
    Image.fromarray(a).save(b, "PNG")
    return b.getvalue()


def estimate_skew(png: bytes, max_deg: float = 15.0) -> float:
    """Angle (degrees, positive = counter-clockwise tilt of the text) that makes text rows sharpest in a projection profile."""
    g = _gray(png)
    h, w = g.shape
    g = cv2.resize(g, (600, max(1, int(h * 600 / w))), interpolation=cv2.INTER_AREA)
    ink = (cv2.threshold(g, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1] > 0).astype(np.float32)
    hh, ww = ink.shape

    def score(angle: float) -> float:
        m = cv2.getRotationMatrix2D((ww / 2, hh / 2), angle, 1.0)
        return float(np.var(cv2.warpAffine(ink, m, (ww, hh)).sum(axis=1)))

    coarse = max(np.arange(-max_deg, max_deg + 0.01, 1.0), key=score)
    return float(max(np.arange(coarse - 1.0, coarse + 1.01, 0.25), key=score))


def deskew(png: bytes, angle: float) -> bytes:
    if abs(angle) < 0.05:
        return png
    with Image.open(io.BytesIO(png)) as im:
        return _encode(im.convert("RGB").rotate(angle, resample=Image.Resampling.BICUBIC, fillcolor=(255, 255, 255)))


def _encode(im: Image.Image) -> bytes:
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def wiener_deblur(png: bytes, sigma: float, nsr: float = 0.003) -> bytes:
    """Wiener deconvolution with a Gaussian point-spread function of width `sigma` pixels. The blur width is unknown, so
    the caller tries several and keeps the reading that the OCR engine is most confident about (the gate still decides)."""
    a = _gray(png).astype(np.float32) / 255.0
    n = int(sigma * 6) | 1
    k = cv2.getGaussianKernel(n, sigma)
    k = (k @ k.T).astype(np.float32)
    big_k = np.fft.fft2(k, s=a.shape)
    shift = np.exp(2j * np.pi * (np.fft.fftfreq(a.shape[0])[:, None] * (n // 2) + np.fft.fftfreq(a.shape[1])[None, :] * (n // 2)))
    big_k = big_k * shift  # centre the kernel so the image does not drift
    x = np.real(np.fft.ifft2(np.fft.fft2(a) * np.conj(big_k) / (np.abs(big_k) ** 2 + nsr)))
    return _png((np.clip(x, 0, 1) * 255).astype(np.uint8))


def clahe(png: bytes, clip: float = 2.0) -> bytes:
    return _png(cv2.createCLAHE(clipLimit=clip, tileGridSize=(8, 8)).apply(_gray(png)))


def upscale(png: bytes, factor: float) -> bytes:
    if factor <= 1.0:
        return png
    g = _gray(png)
    return _png(cv2.resize(g, (int(g.shape[1] * factor), int(g.shape[0] * factor)), interpolation=cv2.INTER_CUBIC))


def preprocess(png: bytes, *, skew_deg: float | None = None, deblur_sigma: float | None = None, nsr: float = 0.003,
               use_clahe: bool = False, upscale_factor: float = 1.0) -> bytes:
    out = png
    if skew_deg:
        out = deskew(out, skew_deg)
    if deblur_sigma:
        out = wiener_deblur(out, deblur_sigma, nsr)
    if use_clahe:
        out = clahe(out)
    return upscale(out, upscale_factor)
