import io
import logging
from pathlib import Path
from typing import Optional, Union
import fitz
from PIL import Image

from app.config import WATERMARK_TEXT, LOGO_PATH

logger = logging.getLogger(__name__)


def apply_watermark_to_pdf(
    input_pdf_path: Union[str, Path],
    output_pdf_path: Union[str, Path],
    watermark_text: Optional[str] = None,
    logo_path: Optional[Union[str, Path]] = None,
    angle_degrees: float = -45.0,
    text_opacity: float = 0.14,
    logo_opacity: float = 0.10,
    text_color: tuple = (0.75, 0.75, 0.75)
) -> Path:
    """
    Applies a diagonal text watermark and optional centered logo to every page of a PDF using PyMuPDF.

    Rules:
    - Drawn BEHIND the table content (overlay=False) so it never obscures any text or tables.
    - Centered on every page.
    - Light grey diagonal text (~45 degrees, ~12-15% opacity).
    - If logo_path exists and image is at least 600 px wide, draws it centered at ~10% opacity;
      otherwise skips silently without error.
    - Page count and layout remain identical to the original PDF.
    """
    in_path = Path(input_pdf_path)
    out_path = Path(output_pdf_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    text = watermark_text if watermark_text is not None else WATERMARK_TEXT
    logo_file = Path(logo_path) if logo_path else LOGO_PATH

    # Check for optional logo
    logo_bytes: Optional[bytes] = None
    logo_aspect: float = 1.0
    if logo_file.is_file():
        try:
            with Image.open(logo_file) as img:
                w, h = img.size
                if w >= 600:
                    rgba = img.convert("RGBA")
                    # Set opacity to ~10%
                    r, g, b, a = rgba.split()
                    a = a.point(lambda p: int(p * logo_opacity))
                    rgba.putalpha(a)
                    buf = io.BytesIO()
                    rgba.save(buf, format="PNG")
                    logo_bytes = buf.getvalue()
                    logo_aspect = h / w
                else:
                    logger.debug("Logo at %s is %d px wide (< 600 px); skipping silently", logo_file, w)
        except Exception as exc:
            logger.warning("Error loading watermark logo from %s: %s; skipping silently", logo_file, exc)

    doc = fitz.open(str(in_path))
    mat = fitz.Matrix(angle_degrees)
    font = fitz.Font("helv")

    for page in doc:
        rect = page.rect
        center = fitz.Point((rect.x0 + rect.x1) / 2.0, (rect.y0 + rect.y1) / 2.0)

        # 1. Draw optional logo behind content
        if logo_bytes:
            try:
                # Size logo to fit comfortably in the center (e.g. max width 280 pt)
                target_w = min(280.0, rect.width * 0.4)
                target_h = target_w * logo_aspect
                logo_rect = fitz.Rect(
                    center.x - target_w / 2.0,
                    center.y - target_h / 2.0,
                    center.x + target_w / 2.0,
                    center.y + target_h / 2.0
                )
                page.insert_image(logo_rect, stream=logo_bytes, overlay=False)
            except Exception as exc:
                logger.warning("Error inserting watermark logo on page: %s", exc)

        # 2. Draw diagonal watermark text centered behind content
        if text:
            # Dynamically calculate font size so it spans ~60-70% of page diagonal
            diagonal = (rect.width ** 2 + rect.height ** 2) ** 0.5
            target_text_length = diagonal * 0.65
            # Font measurement at 1 pt
            base_len = font.text_length(text, fontsize=1.0)
            if base_len > 0:
                fontsize = max(24.0, min(54.0, target_text_length / base_len))
            else:
                fontsize = 40.0

            text_len = font.text_length(text, fontsize=fontsize)
            # Center the text before applying rotation around the page center
            start_pt = fitz.Point(center.x - text_len / 2.0, center.y + fontsize / 3.0)

            page.insert_text(
                start_pt,
                text,
                fontsize=fontsize,
                fontname="helv",
                color=text_color,
                fill_opacity=text_opacity,
                morph=(center, mat),
                overlay=False
            )

    doc.save(str(out_path))
    doc.close()
    return out_path
