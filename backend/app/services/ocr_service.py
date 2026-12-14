import asyncio
import io
import logging
import os
from pathlib import Path
from typing import Any, Dict

import cv2
import numpy as np
import pytesseract
from PIL import Image

from app.config import get_settings

logger = logging.getLogger(__name__)

ALLOWED_IMAGE_FORMATS = {"PNG", "JPEG", "WEBP"}
MAX_WIDTH = 4096
MAX_HEIGHT = 4096
MAX_PIXELS = 16_000_000


def _configure_tesseract() -> None:
    settings = get_settings()
    if settings.TESSERACT_CMD:
        pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD
        return
    if os.name == "nt":
        default_win = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
        if default_win.exists():
            pytesseract.pytesseract.tesseract_cmd = str(default_win)


def validate_image_bytes(image_bytes: bytes, max_bytes: int) -> tuple[Image.Image, str]:
    if not image_bytes:
        raise ValueError("Uploaded file is empty.")
    if len(image_bytes) > max_bytes:
        raise ValueError(f"Uploaded image exceeds the {max_bytes // (1024 * 1024)} MB limit.")

    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            fmt = (img.format or "").upper()
            if fmt not in ALLOWED_IMAGE_FORMATS:
                raise ValueError("Unsupported image format. Only PNG, JPEG, and WEBP are allowed.")
            width, height = img.size
            if width <= 0 or height <= 0 or width > MAX_WIDTH or height > MAX_HEIGHT or (width * height) > MAX_PIXELS:
                raise ValueError(f"Image dimensions ({width}x{height}) exceed allowed limits (max {MAX_WIDTH}x{MAX_HEIGHT}).")
            img.load()
            rgb_img = img.convert("RGB")
            return rgb_img, fmt
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Invalid or corrupted image file.") from exc


def _extract_ocr_sync(image_bytes: bytes, max_bytes: int) -> Dict[str, Any]:
    _configure_tesseract()
    pil_img, fmt = validate_image_bytes(image_bytes, max_bytes)
    width, height = pil_img.size

    # Preprocess with OpenCV: grayscale, upscale small images, adaptive threshold / denoise
    np_img = np.array(pil_img)
    gray = cv2.cvtColor(np_img, cv2.COLOR_RGB2GRAY)
    if width < 900:
        scale = 2.0
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    denoised = cv2.bilateralFilter(gray, 5, 50, 50)
    processed_pil = Image.fromarray(denoised)

    try:
        data = pytesseract.image_to_data(processed_pil, output_type=pytesseract.Output.DICT)
    except pytesseract.TesseractNotFoundError as exc:
        raise RuntimeError("Tesseract OCR binary is not installed or not configured on this server.") from exc

    words = []
    confidences = []
    for txt, conf in zip(data.get("text", []), data.get("conf", [])):
        cleaned = (txt or "").strip()
        if cleaned:
            words.append(cleaned)
        try:
            c_val = float(conf)
            if c_val >= 0:
                confidences.append(c_val)
        except (TypeError, ValueError):
            pass

    extracted_text = pytesseract.image_to_string(processed_pil).strip()
    avg_confidence = round(sum(confidences) / len(confidences), 2) if confidences else 0.0

    warnings = []
    if not extracted_text:
        warnings.append("No readable text could be extracted from the screenshot.")
    elif len(extracted_text) < 15:
        warnings.append("Very little text was extracted; OCR results may be incomplete.")
    if avg_confidence > 0 and avg_confidence < 60.0:
        warnings.append(f"Low OCR confidence ({avg_confidence:.1f}%); please review or edit the extracted text.")

    return {
        "extracted_text": extracted_text,
        "average_confidence": avg_confidence,
        "word_count": len(words),
        "format": fmt,
        "dimensions": {"width": width, "height": height},
        "warnings": warnings,
    }


async def run_ocr_extraction(image_bytes: bytes, max_bytes: int) -> Dict[str, Any]:
    return await asyncio.to_thread(_extract_ocr_sync, image_bytes, max_bytes)
