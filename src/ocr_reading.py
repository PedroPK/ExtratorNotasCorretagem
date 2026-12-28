"""OCR de imagem com o RapidOCR.

Fica num módulo próprio, sem a aplicação web, para o processo leitor carregar só
o que a leitura da imagem usa.
"""

from __future__ import annotations

from io import BytesIO
from typing import Any

from PIL import Image

_OCR_ENGINE: Any = None


def _get_ocr_engine() -> Any:
    """Carrega o RapidOCR uma vez. O modelo é o mesmo no Windows, macOS e Linux."""
    global _OCR_ENGINE
    if _OCR_ENGINE is not None:
        return _OCR_ENGINE

    from rapidocr import RapidOCR

    # pt é um modelo de reconhecimento do PP-OCRv6, o mesmo binário em qualquer sistema.
    _OCR_ENGINE = RapidOCR(params={"Rec.lang_type": "pt"})
    return _OCR_ENGINE


def _quad_to_normalized_bbox(box: Any, width: int, height: int) -> list[float]:
    """Converte um quadrilátero em pixels (origem no topo) para [x, y, w, h] normalizado.

    A origem de y fica no canto inferior esquerdo, no mesmo formato usado pela ordenação
    de leitura (topo da imagem primeiro, depois da esquerda para a direita).
    """
    points = list(box)
    xs = [float(point[0]) for point in points]
    ys = [float(point[1]) for point in points]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    safe_width = max(float(width), 1.0)
    safe_height = max(float(height), 1.0)
    x = x_min / safe_width
    w = (x_max - x_min) / safe_width
    h = (y_max - y_min) / safe_height
    y = 1.0 - (y_max / safe_height)
    return [x, y, w, h]


def _iter_ocr_detections(output: Any):
    """Normaliza a saída do RapidOCR (objeto novo ou tupla antiga) em texto, score e caixa."""
    if output is None:
        return

    if isinstance(output, tuple) and output and isinstance(output[0], list):
        for item in output[0]:
            if not item or len(item) < 3:
                continue
            yield str(item[1]), float(item[2]), item[0]
        return

    texts = getattr(output, "txts", None) or ()
    scores = getattr(output, "scores", None) or ()
    boxes = getattr(output, "boxes", None)
    if boxes is None:
        return
    for text, score, box in zip(texts, scores, boxes):
        yield str(text), float(score), box


def ler_imagem(image_bytes: bytes) -> list[tuple]:
    """Roda no processo leitor."""
    return recognize(Image.open(BytesIO(image_bytes)))


def recognize(image: Image.Image) -> list[tuple]:
    """Lê o texto da imagem e devolve (texto, confiança, bbox normalizado)."""
    engine = _get_ocr_engine()
    rgb = image.convert("RGB")
    encoded = BytesIO()
    rgb.save(encoded, format="PNG")
    output = engine(encoded.getvalue())

    detections = []
    for text, score, box in _iter_ocr_detections(output):
        cleaned = text.strip()
        if not cleaned:
            continue
        detections.append((cleaned, score, _quad_to_normalized_bbox(box, rgb.width, rgb.height)))
    return detections
