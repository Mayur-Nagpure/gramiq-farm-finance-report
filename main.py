from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from typing import List, Optional
from pydantic import BaseModel

import io
import os
from datetime import datetime, date

# PDF + chart libs
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
)
import matplotlib.pyplot as plt

app = FastAPI()

# Template & static setup
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")


# ---------- Data models ----------

class LineItem(BaseModel):
    category: str
    amount: float
    date: date
    description: Optional[str] = ""


class FormData(BaseModel):
    farmer_name: str
    crop_name: str
    season: str
    total_acres: float
    total_production: float
    date_of_sowing: date
    date_of_harvest: date
    location: str

    expenses: List[LineItem]
    incomes: List[LineItem]


# ---------- Utility functions ----------

def make_chart(total_income: float, total_expense: float) -> io.BytesIO:
    labels = ["Total Income", "Total Expense"]
    values = [total_income, total_expense]

    fig, ax = plt.subplots()
    ax.bar(labels, values)
    ax.set_ylabel("Amount")
    ax.set_title("Income vs Expense")

    buf = io.BytesIO()
    plt.tight_layout()

    try:
        fig.savefig(buf, format="png")
    except Exception as e:
        print("Chart save error:", e)

    plt.close(fig)
    buf.seek(0)
    return buf


def build_pdf(data: FormData) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

    # ---- Calculations ----
    total_income = sum(i.amount for i in data.incomes)
    total_expense = sum(e.amount for e in data.expenses)
    profit_or_loss = total_income - total_expense
    cost_per_acre = total_expense / data.total_acres if data.total_acres else 0

    year = data.date_of_sowing.year
    report_title = f"{data.crop_name}_{data.total_acres}acres_{data.season}_{year}"
    generated_at = datetime.now().strftime("%d-%m-%Y %H:%M")

    # ---- Header & footer should be INSIDE build_pdf ----
    def header_footer(canvas, doc_):
        canvas.saveState()

        logo_path = os.path.abspath("static/logo.png")
        print("Using logo path:", logo_path)

        try:
            canvas.drawImage(logo_path, 40, 780, width=60, height=60, mask='auto')
        except Exception as e:
            print("ERROR loading logo:", e)
            canvas.drawString(40, 800, "GramIQ")

        canvas.setFont("Helvetica-Bold", 12)
        canvas.drawRightString(550, 800, report_title)

        canvas.setFont("Helvetica", 10)
        canvas.drawString(120, 770, f"Farmer: {data.farmer_name}")
        canvas.drawRightString(550, 770, f"Generated: {generated_at}")

        canvas.setFont("Helvetica-Oblique", 8)
        canvas.drawCentredString(300, 20, "Proudly maintained accounting with GramIQ")
        canvas.restoreState()

    # ---- Section 1: Finance Summary ----
    story.append(Spacer(1, 40))
    story.append(Paragraph("<b>Section 1: Finance Summary</b>", styles["Heading2"]))


    summary_lines = [
        f"Farmer Name: {data.farmer_name}",
        f"Crop: {data.crop_name}",
        f"Season: {data.season}",
        f"Location: {data.location}",
        f"Total Acres: {data.total_acres}",
        f"Total Production: {data.total_production}",
        f"Total Income: {total_income}",
        f"Total Expense: {total_expense}",
        f"Profit / Loss: {profit_or_loss}",
        f"Cost of cultivation per acre: {cost_per_acre:.2f}",
    ]

    for line in summary_lines:
        story.append(Paragraph(line, styles["Normal"]))
        story.append(Spacer(1, 4))

    story.append(Spacer(1, 12))

    # Chart image
    chart_buf = make_chart(total_income, total_expense)
    chart_img = Image(chart_buf, width=350, height=220)
    story.append(Paragraph("Income vs Expense Chart", styles["Heading3"]))
    story.append(chart_img)
    story.append(PageBreak())

    # ---- Section 3: Expense Breakdown ----
    story.append(Paragraph("<b>Section 3: Expense Breakdown</b>", styles["Heading2"]))
    expense_data = [["Category", "Amount", "Date", "Description"]]

    for e in data.expenses:
        expense_data.append([
            e.category,
            f"{e.amount:.2f}",
            e.date.strftime("%d-%m-%Y"),
            e.description or "",
        ])

    expense_table = Table(expense_data, repeatRows=1)
    expense_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightblue),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (1, 1), (1, -1), "RIGHT"),
    ]))
    story.append(expense_table)
    story.append(PageBreak())

    # ---- Section 4: Income Breakdown ----
    story.append(Paragraph("<b>Section 4: Income Breakdown</b>", styles["Heading2"]))
    income_data = [["Category", "Amount", "Date", "Description"]]

    for i in data.incomes:
        income_data.append([
            i.category,
            f"{i.amount:.2f}",
            i.date.strftime("%d-%m-%Y"),
            i.description or "",
        ])

    income_table = Table(income_data, repeatRows=1)
    income_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgreen),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (1, 1), (1, -1), "RIGHT"),
    ]))
    story.append(income_table)
    story.append(PageBreak())

    # ---- Section 5: Ledger (merged income + expense) ----
    story.append(Paragraph("<b>Section 5: Ledger</b>", styles["Heading2"]))

    ledger_rows = []
    for e in data.expenses:
        ledger_rows.append({
            "date": e.date,
            "particulars": e.category,
            "type": "Expense",
            "description": e.description or "",
            "amount": e.amount,
        })
    for i in data.incomes:
        ledger_rows.append({
            "date": i.date,
            "particulars": i.category,
            "type": "Income",
            "description": i.description or "",
            "amount": i.amount,
        })

    # sort by date
    ledger_rows.sort(key=lambda r: r["date"])

    ledger_data = [["Date", "Particulars", "Type", "Description", "Amount"]]
    for r in ledger_rows:
        ledger_data.append([
            r["date"].strftime("%d-%m-%Y"),
            r["particulars"],
            r["type"],
            r["description"],
            f"{r['amount']:.2f}",
        ])

    ledger_table = Table(ledger_data, repeatRows=1)
    ledger_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (4, 1), (4, -1), "RIGHT"),
    ]))
    story.append(ledger_table)

    # build PDF
    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes


# ---------- Routes ----------

@app.get("/", response_class=HTMLResponse)
async def show_form(request: Request):
    return templates.TemplateResponse("form.html", {"request": request})


@app.post("/generate-pdf")
async def generate_pdf(
    request: Request,
    farmer_name: str = Form(...),
    crop_name: str = Form(...),
    season: str = Form(...),
    total_acres: float = Form(...),
    total_production: float = Form(...),
    date_of_sowing: str = Form(...),
    date_of_harvest: str = Form(...),
    location: str = Form(...),

    expense_category: List[str] = Form([]),
    expense_amount: List[float] = Form([]),
    expense_date: List[str] = Form([]),
    expense_description: List[str] = Form([]),

    income_category: List[str] = Form([]),
    income_amount: List[float] = Form([]),
    income_date: List[str] = Form([]),
    income_description: List[str] = Form([]),
):
    # convert to Pydantic structures

    sowing_date = date.fromisoformat(date_of_sowing)
    harvest_date = date.fromisoformat(date_of_harvest)

    expenses: List[LineItem] = []
    for c, a, d, desc in zip(
        expense_category, expense_amount, expense_date, expense_description
    ):
        expenses.append(LineItem(
            category=c,
            amount=a,
            date=date.fromisoformat(d),
            description=desc,
        ))

    incomes: List[LineItem] = []
    for c, a, d, desc in zip(
        income_category, income_amount, income_date, income_description
    ):
        incomes.append(LineItem(
            category=c,
            amount=a,
            date=date.fromisoformat(d),
            description=desc,
        ))

    form_data = FormData(
        farmer_name=farmer_name,
        crop_name=crop_name,
        season=season,
        total_acres=total_acres,
        total_production=total_production,
        date_of_sowing=sowing_date,
        date_of_harvest=harvest_date,
        location=location,
        expenses=expenses,
        incomes=incomes,
    )

    pdf_bytes = build_pdf(form_data)
    

    # dynamic filename: crop_acres_season_year.pdf
    filename = f"{form_data.crop_name}_{form_data.total_acres}acres_{form_data.season}_{form_data.date_of_sowing.year}.pdf"

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        },
    )
