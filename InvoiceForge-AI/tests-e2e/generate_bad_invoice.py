"""Generate a malformed invoice: missing invoice number + totals don't reconcile.

Goal: exercise the validation/correction loop and (likely) end in `needs_review`.
"""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

OUT = Path(__file__).parent / "bad_invoice.png"

W, H = 900, 1000
img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)
try:
    font = ImageFont.truetype("arial.ttf", 22)
    bold = ImageFont.truetype("arialbd.ttf", 30)
    small = ImageFont.truetype("arial.ttf", 18)
except Exception:
    font = ImageFont.load_default()
    bold = font
    small = font

# Intentionally:
#  - no invoice number / no invoice date
#  - line items sum to 300, but subtotal printed as 250 and total as 999.99
#  - tax printed but doesn't reconcile

lines = [
    (40, 40, "INVOICE", bold),
    (40, 90, "Globex Mystery Vendor", font),
    # no invoice number, no date
    (40, 200, "Bill To:", font),
    (40, 230, "Unknown Customer", small),
    (40, 320, "Description", font),
    (450, 320, "Qty", font),
    (550, 320, "Unit Price", font),
    (730, 320, "Amount", font),
    (40, 370, "Item A", small),
    (450, 370, "1", small),
    (550, 370, "100.00", small),
    (730, 370, "100.00", small),
    (40, 400, "Item B", small),
    (450, 400, "2", small),
    (550, 400, "100.00", small),
    (730, 400, "200.00", small),
    (550, 520, "Subtotal:", font),
    (730, 520, "250.00", font),  # WRONG: items sum to 300
    (550, 555, "Tax:", font),
    (730, 555, "30.00", font),
    (550, 595, "Total (USD):", bold),
    (730, 595, "999.99", bold),  # WRONG: should be 330
    (40, 700, "Notes: discrepancy on purpose.", small),
]
for x, y, text, f in lines:
    d.text((x, y), text, fill="black", font=f)

d.line([(30, 350), (W - 30, 350)], fill="black", width=2)
d.line([(30, 440), (W - 30, 440)], fill="black", width=1)
d.line([(540, 630), (W - 30, 630)], fill="black", width=2)

img.save(OUT)
print(f"Wrote {OUT}")
