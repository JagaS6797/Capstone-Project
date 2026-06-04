"""Generate a sample invoice image for testing InvoiceForge-AI end-to-end."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

OUT = Path(__file__).parent / "sample_invoice.png"

W, H = 900, 1100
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

lines = [
    (40, 40, "INVOICE", bold),
    (40, 90, "Acme Office Supplies, Inc.", font),
    (40, 120, "1234 Market Street, San Francisco, CA 94103", small),
    (600, 90, "Invoice #: INV-2026-0042", font),
    (600, 120, "Invoice Date: 2026-06-01", small),
    (600, 145, "Due Date: 2026-07-01", small),
    (40, 200, "Bill To:", font),
    (40, 230, "Contoso Ltd.", small),
    (40, 255, "500 Elm Avenue, Seattle, WA 98101", small),
    (40, 320, "Description", font),
    (450, 320, "Qty", font),
    (550, 320, "Unit Price", font),
    (730, 320, "Amount", font),
    (40, 370, "Wireless Mouse", small),
    (450, 370, "10", small),
    (550, 370, "25.00", small),
    (730, 370, "250.00", small),
    (40, 400, "Mechanical Keyboard", small),
    (450, 400, "5", small),
    (550, 400, "75.00", small),
    (730, 400, "375.00", small),
    (40, 430, "USB-C Hub", small),
    (450, 430, "8", small),
    (550, 430, "45.00", small),
    (730, 430, "360.00", small),
    (550, 520, "Subtotal:", font),
    (730, 520, "985.00", font),
    (550, 555, "Tax (10%):", font),
    (730, 555, "98.50", font),
    (550, 595, "Total (USD):", bold),
    (730, 595, "1083.50", bold),
    (40, 700, "Notes: Thank you for your business.", small),
]
for x, y, text, f in lines:
    d.text((x, y), text, fill="black", font=f)

d.line([(30, 350), (W - 30, 350)], fill="black", width=2)
d.line([(30, 470), (W - 30, 470)], fill="black", width=1)
d.line([(540, 630), (W - 30, 630)], fill="black", width=2)

img.save(OUT)
print(f"Wrote {OUT}")
