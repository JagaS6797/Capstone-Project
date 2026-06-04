"""Generate two PDFs for end-to-end testing:
  - good_invoice.pdf  → reconciles cleanly
  - bad_invoice.pdf   → missing fields + arithmetic discrepancies

Uses Pillow's native PDF writer so no extra deps are required.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).parent


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "arialbd.ttf" if bold else "arial.ttf"
    try:
        return ImageFont.truetype(name, size)
    except Exception:
        return ImageFont.load_default()


def _render(lines, out: Path) -> None:
    W, H = 900, 1100
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    for x, y, text, f in lines:
        d.text((x, y), text, fill="black", font=f)
    # Visual lines (cosmetic)
    d.line([(30, 350), (W - 30, 350)], fill="black", width=2)
    d.line([(540, 630), (W - 30, 630)], fill="black", width=2)
    img.save(out, "PDF", resolution=200.0)
    print(f"Wrote {out}")


def good_invoice() -> None:
    body = _font(22)
    bold = _font(30, bold=True)
    small = _font(18)
    lines = [
        (40, 40, "INVOICE", bold),
        (40, 90, "Stark Industries", body),
        (40, 120, "200 Park Avenue, New York, NY 10166", small),
        (600, 90, "Invoice #: INV-PDF-9001", body),
        (600, 120, "Invoice Date: 2026-05-15", small),
        (600, 145, "Due Date: 2026-06-15", small),
        (40, 200, "Bill To:", body),
        (40, 230, "Wayne Enterprises", small),
        (40, 255, "1007 Mountain Drive, Gotham, NJ 07001", small),
        (40, 320, "Description", body),
        (450, 320, "Qty", body),
        (550, 320, "Unit Price", body),
        (730, 320, "Amount", body),
        (40, 370, "Arc Reactor Module", small),
        (450, 370, "2", small),
        (550, 370, "500.00", small),
        (730, 370, "1000.00", small),
        (40, 400, "Repulsor Assembly", small),
        (450, 400, "4", small),
        (550, 400, "250.00", small),
        (730, 400, "1000.00", small),
        (40, 430, "JARVIS Service Hour", small),
        (450, 430, "10", small),
        (550, 430, "100.00", small),
        (730, 430, "1000.00", small),
        (550, 520, "Subtotal:", body),
        (730, 520, "3000.00", body),
        (550, 555, "Tax (10%):", body),
        (730, 555, "300.00", body),
        (550, 595, "Total (USD):", bold),
        (730, 595, "3300.00", bold),
        (40, 700, "Notes: Net-30. Thank you.", small),
    ]
    _render(lines, OUT_DIR / "good_invoice.pdf")


def bad_invoice() -> None:
    body = _font(22)
    bold = _font(30, bold=True)
    small = _font(18)
    lines = [
        (40, 40, "INVOICE", bold),
        (40, 90, "Cyberdyne Systems", body),
        # NO invoice number, NO date
        (40, 200, "Bill To:", body),
        (40, 230, "Skynet Holdings", small),
        (40, 320, "Description", body),
        (450, 320, "Qty", body),
        (550, 320, "Unit Price", body),
        (730, 320, "Amount", body),
        (40, 370, "T-800 Maintenance", small),
        (450, 370, "3", small),
        (550, 370, "400.00", small),
        (730, 370, "1200.00", small),
        (40, 400, "Neural Net Tuning", small),
        (450, 400, "1", small),
        (550, 400, "600.00", small),
        (730, 400, "600.00", small),
        # Items sum to 1800 but printed subtotal & total are inconsistent
        (550, 520, "Subtotal:", body),
        (730, 520, "1500.00", body),  # WRONG (should be 1800)
        (550, 555, "Tax:", body),
        (730, 555, "180.00", body),
        (550, 595, "Total (USD):", bold),
        (730, 595, "7777.77", bold),  # WRONG (should be 1980)
        (40, 700, "Notes: numbers deliberately broken.", small),
    ]
    _render(lines, OUT_DIR / "bad_invoice.pdf")


if __name__ == "__main__":
    good_invoice()
    bad_invoice()
