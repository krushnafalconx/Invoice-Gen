import os
import multiprocessing
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle

# ---------- LOGO PATH (absolute, relative to this file) ----------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(BASE_DIR, "emirates_logo_fixed.jpg")


# ---------- ADDRESS WRAP HELPER ----------
def draw_address_block(c, address_text, x, start_y, line_height=12):
    parts = [p.strip() for p in str(address_text).split(",") if p.strip()]
    if len(parts) >= 2:
        lines = parts[:-2] + [parts[-2] + " " + parts[-1]]
    else:
        lines = parts

    y = start_y
    for line in lines:
        c.drawString(x, y, line)
        y -= line_height
    return y


# ---------- SAFE FLOAT HELPER ----------
def safe_float(val, default=0.0):
    try:
        f = float(val)
        return 0.0 if pd.isna(f) else f
    except Exception:
        return default


# ---------- SINGLE INVOICE CREATOR ----------
def create_invoice(row_dict, output_folder):
    file_name = os.path.join(output_folder, f"{row_dict['InvoiceNumber']}.pdf")
    c = canvas.Canvas(file_name, pagesize=A4)
    c.setPageCompression(1)
    width, height = A4

    # ---------- LOGO ----------
    if os.path.exists(LOGO_PATH):
        try:
            c.drawImage(
                LOGO_PATH,
                width - 150, height - 165,
                width=100, height=65,
                preserveAspectRatio=True,
                mask="auto",
            )
        except Exception:
            pass

    # ---------- HEADER ----------
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(width / 2, height - 80, "Tax Invoice")
    c.setFont("Helvetica", 9)
    c.drawString(width - 140, height - 95, "Original for recipient")

    # ---------- SELLER INFO ----------
    c.setFont("Helvetica-Bold", 11)
    c.drawString(width - 180, height - 180, "Emirates")
    c.setFont("Helvetica", 9)
    c.drawString(width - 180, height - 195, "GSTIN: 07AAACE1237C2ZA")
    c.drawString(width - 180, height - 210, "DLF CENTRE, 5TH FLOOR,")
    c.drawString(width - 180, height - 225, "PARLIAMENT STREET,")
    c.drawString(width - 180, height - 240, "CONNAUGHT PLACE, NEW DELHI")
    c.drawString(width - 180, height - 255, "India")

    # ---------- BILLED TO ----------
    y_start = height - 180
    c.setFont("Helvetica", 11)
    c.drawString(50, y_start, "Billed to:")
    c.setFont("Helvetica-Bold", 10)
    c.drawString(50, y_start - 15, str(row_dict.get("BilledTo", "")))
    c.setFont("Helvetica", 10)
    c.drawString(50, y_start - 30, f"GSTIN: {row_dict.get('GSTIN', '')}")

    addr_y_next = draw_address_block(
        c, row_dict.get("Address", ""),
        x=50, start_y=y_start - 45, line_height=12
    )

    place_supply_y = addr_y_next - 10
    c.drawString(50, place_supply_y, f"Place of supply: {row_dict.get('PlaceOfSupply', '')}")

    # ---------- INVOICE DETAILS ----------
    c.setFont("Helvetica", 11)
    details_y = place_supply_y - 30

    c.setFillColorRGB(0.5, 0.86, 1)
    c.drawString(50, details_y, f"Invoice Number: {row_dict.get('InvoiceNumber', '')}")
    c.setFillColorRGB(0, 0, 0)

    c.drawString(50, details_y - 15, f"Ticket/Document number: {row_dict.get('TicketNumber', '')}")

    date_val = row_dict.get("InvoiceDate", "")
    date_str = date_val.strftime("%d-%m-%Y") if hasattr(date_val, "strftime") else str(date_val)

    c.drawString(50, details_y - 30, f"Invoice Date: {date_str}")
    c.drawString(50, details_y - 45, "Whether tax payable under Reverse Charge Mechanism: No")

    # ---------- TABLE HEADER ----------
    table_y = details_y - 75

    c.setFillColorRGB(0.9, 0.9, 0.9)
    c.rect(45, table_y - 8, width - 90, 18, fill=True, stroke=0)
    c.setFillColorRGB(0, 0, 0)
    c.setFont("Helvetica-Bold", 9)

    x_item          = 50
    x_hsn           = 150
    x_total_value   = 250
    x_taxable_value = 330
    x_tax_percent   = 380
    x_tax_amount    = 450
    x_total_invoice = 550

    c.drawString(x_item, table_y, "Item")
    c.drawString(x_hsn,  table_y, "HSN")
    c.drawRightString(x_total_value,   table_y, "Total Value")
    c.drawRightString(x_taxable_value, table_y, "Taxable Value")
    c.drawRightString(x_tax_percent,   table_y, "Tax %")
    c.drawRightString(x_tax_amount,    table_y, "Tax Amount")
    c.drawRightString(x_total_invoice, table_y, "Total Invoice Amount")
    c.line(45, table_y - 12, width - 45, table_y - 12)

    # ---------- TABLE ROW ----------
    c.setFont("Helvetica", 9)

    cgst = safe_float(row_dict.get("CGST", 0))
    sgst = safe_float(row_dict.get("SGST", 0))
    igst = safe_float(row_dict.get("IGST", 0))

    two_line_tax = (igst == 0.0)
    row_height   = 32 if two_line_tax else 16
    mid_y        = table_y - 16 - (row_height / 2)

    c.drawString(x_item, mid_y, str(row_dict.get("Item", "")))
    c.drawString(x_hsn,  mid_y, str(row_dict.get("HSN",  "")))

    c.drawRightString(x_total_value,   mid_y, f"{safe_float(row_dict.get('TotalValue',   0)):.2f}")
    c.drawRightString(x_taxable_value, mid_y, f"{safe_float(row_dict.get('TaxableValue', 0)):.2f}")
    c.drawRightString(x_tax_percent,   mid_y, f"{safe_float(row_dict.get('TaxRate',      0)):.2f}")

    if two_line_tax:
        c.drawRightString(x_tax_amount, mid_y + 6, f"CGST: {cgst:.2f}")
        c.drawRightString(x_tax_amount, mid_y - 6, f"SGST: {sgst:.2f}")
    else:
        c.drawRightString(x_tax_amount, mid_y, f"IGST: {igst:.2f}")

    c.drawRightString(x_total_invoice, mid_y, f"{safe_float(row_dict.get('TotalAmount', 0)):.2f}")

    bottom_line_y = table_y - (12 + row_height + 4)
    c.line(45, bottom_line_y, width - 45, bottom_line_y)

    # ---------- AMOUNT IN WORDS ----------
    c.setFont("Helvetica", 10)
    c.drawString(50, table_y - 75, f"Amount in words: {row_dict.get('AmountInWords', '')}")

    # ---------- FOR EMIRATES + DECLARATION ----------
    c.setFont("Helvetica", 10)
    c.drawRightString(width - 50, table_y - 85, "For Emirates")

    declaration_text = (
        "I/We hereby declare that though our aggregate turnover in any preceding financial "
        "year from 2017-18 onwards is more than the aggregate turnover notified under "
        "sub-rule (4) of rule 48, we are not required to prepare an invoice in terms of "
        "the provisions of the said sub-rule."
    )
    decl_style = ParagraphStyle(name="Declaration", fontSize=7, leading=10)
    p = Paragraph(declaration_text, decl_style)
    p.wrap(width - 100, 200)
    p.drawOn(c, 50, table_y - 120)

    c.save()


# ---------- MAIN FUNCTION USED BY FLASK ----------
def generate_all_invoices(excel_path, output_folder):
    df = pd.read_excel(excel_path)
    os.makedirs(output_folder, exist_ok=True)

    rows = df.to_dict(orient="records")
    num_workers = min(multiprocessing.cpu_count(), len(rows))

    with ThreadPoolExecutor(max_workers=num_workers) as executor:
        futures = [
            executor.submit(create_invoice, row, output_folder)
            for row in rows
        ]
        for future in as_completed(futures):
            exc = future.exception()
            if exc:
                raise exc

    return len(rows)