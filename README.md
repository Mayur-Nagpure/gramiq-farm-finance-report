# GramIQ Farm Finance Report Generator
Backend Developer Intern – Technical Assignment

This project is a backend application that accepts **farm finance data** through a web form and generates a **professionally formatted PDF report** containing:

- Farmer & crop details  
- Finance summary  
- Income vs Expense chart  
- Expense & income tables  
- Auto-generated ledger  
- GramIQ logo + header on every page  
- Footer on every page  

---

##  Tech Stack

| Component | Technology |
|----------|------------|
| Backend Framework | **FastAPI** |
| Template Engine | **Jinja2** |
| PDF Generator | **ReportLab** |
| Charting Library | **Matplotlib** |
| Server | **Uvicorn** |
| Data Validation | **Pydantic** |

---

##  Setup Instructions

Follow these steps to run the project locally:

### **1️ Clone the Repository**

git clone https://github.com/Mayur-Nagpure/gramiq-farm-finance-report.git
cd gramiq-farm-finance-report

### **2 Install Dependencies**

pip install -r requirements.txt

### **3 Start the Server**

uvicorn main:app --reload

### **4 Open the Application**

http://127.0.0.1:8000/

---

## How to Use
Step 1 — Fill Out the Form

Enter details:
Farmer name
Crop name
Season
Acres
Production
Sowing & harvest dates
Location
Add multiple income & expense rows

Step 2 — Generate PDF

Click Generate PDF.

The backend will:

Validate and parse inputs
Compute:
Total income
Total expense
Profit/Loss
Cost per acre
Generate an Income vs Expense chart

Build a clean PDF with:

Header (logo + title + farmer + timestamp)
Summary section
Expense & income tables
Merged ledger
Footer
Step 3 — Download & View PDF
PDF will include:
GramIQ logo on each page
Dynamic title (crop_acres_season_year.pdf)
Finance summary
Chart
Tables
Ledger
Footer text

---

## Libraries Used

FastAPI
Uvicorn
Jinja2
ReportLab
Matplotlib
Pydantic
python-multipart

