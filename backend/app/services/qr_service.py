import asyncio
from typing import Any, Dict, List

import cv2
import numpy as np

from app.services.ocr_service import validate_image_bytes


def classify_qr_payload(payload: str) -> str:
    stripped = payload.strip()
    lower = stripped.lower()
    if lower.startswith("upi://"):
        return "upi_payment_uri"
    if lower.startswith("http://") or lower.startswith("https://") or lower.startswith("www."):
        return "url"
    if lower.startswith("wifi:"):
        return "wifi_config"
    if lower.startswith("tel:") or lower.startswith("smsto:") or lower.startswith("mailto:"):
        return "contact_action"
    return "plain_text"


def _decode_qr_sync(image_bytes: bytes, max_bytes: int) -> Dict[str, Any]:
    pil_img, fmt = validate_image_bytes(image_bytes, max_bytes)
    rgb = np.array(pil_img)
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)

    detector = cv2.QRCodeDetector()
    candidates: List[str] = []

    # Try multiple preprocessing passes to reliably decode noisy/small QR screenshots
    attempts = [
        bgr,
        gray,
        cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1],
        cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC),
    ]

    for img_variant in attempts:
        try:
            retval, decoded_info, _, _ = detector.detectAndDecodeMulti(img_variant)
            if retval and decoded_info:
                for item in decoded_info:
                    if item and item.strip():
                        candidates.append(item.strip())
        except Exception:
            pass
        if not candidates:
            try:
                single, _, _ = detector.detectAndDecode(img_variant)
                if single and single.strip():
                    candidates.append(single.strip())
            except Exception:
                pass
        if candidates:
            break

    unique_payloads = list(dict.fromkeys(candidates))
    if not unique_payloads:
        return {
            "decoded": False,
            "payloads": [],
            "primary_payload": "",
            "payload_type": "none",
            "format": fmt,
            "dimensions": {"width": pil_img.size[0], "height": pil_img.size[1]},
        }

    primary = unique_payloads[0]
    return {
        "decoded": True,
        "payloads": unique_payloads,
        "primary_payload": primary,
        "payload_type": classify_qr_payload(primary),
        "format": fmt,
        "dimensions": {"width": pil_img.size[0], "height": pil_img.size[1]},
    }


async def decode_qr_image(image_bytes: bytes, max_bytes: int) -> Dict[str, Any]:
    return await asyncio.to_thread(_decode_qr_sync, image_bytes, max_bytes)
