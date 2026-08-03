# import pandas as pd
# from openpyxl import load_workbook

# # ---- Update these ----
# INPUT_FILE = r"D:\Medtronic\Sales Outbound Call Agent\21_July_Batches_Sales_Call.xlsx"
# OUTPUT_FILE = "Reach_Out_List_Updated_Dates.xlsx"
# DATE_COLUMN = "last_email_sent"
# # -----------------------

# def ordinal(n: int) -> str:
#     if 11 <= (n % 100) <= 13:
#         suffix = "th"
#     else:
#         suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
#     return f"{n}{suffix}"

# def format_pretty_date(date_val):
#     if pd.isna(date_val) or date_val == "":
#         return ""
#     # dayfirst=False because your dates are M/D/YYYY (e.g. 6/11/26 = June 11)
#     dt = pd.to_datetime(date_val, dayfirst=False, errors="coerce")
#     if pd.isna(dt):
#         return date_val
#     return f"{ordinal(dt.day)} {dt.strftime('%B')}"

# df = pd.read_excel(INPUT_FILE)
# df[DATE_COLUMN] = df[DATE_COLUMN].apply(format_pretty_date)

# wb = load_workbook(INPUT_FILE)
# ws = wb.active

# headers = [cell.value for cell in ws[1]]
# col_idx = headers.index(DATE_COLUMN) + 1

# for row_idx, value in enumerate(df[DATE_COLUMN], start=2):
#     ws.cell(row=row_idx, column=col_idx, value=value)

# wb.save(OUTPUT_FILE)
# print(f"Saved: {OUTPUT_FILE}")


import pandas as pd
import re
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

# ---- Update these ----
INPUT_FILE = "D:\Medtronic\Sales Outbound Call Agent\Automate AUS AI Calling100.xlsx"
OUTPUT_FILE = "Automate_AUS_AI_Calling100_Formatted.xlsx"
# -----------------------

def ordinal(n: int) -> str:
    if 11 <= (n % 100) <= 13:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"

def format_pretty_date(date_val):
    if pd.isna(date_val) or date_val == "":
        return ""
    dt = pd.to_datetime(date_val, errors="coerce")
    if pd.isna(dt):
        return date_val
    return f"{ordinal(dt.day)} {dt.strftime('%B')}"

def clean_phone(phone_val):
    if pd.isna(phone_val):
        return ""
    # Strip everything except digits
    digits = re.sub(r"\D", "", str(phone_val))
    return digits

# ---- Load source file ----
df = pd.read_excel(INPUT_FILE)

# ---- Build the new dataframe in the target format ----
out = pd.DataFrame()
out["Full Name"] = df["First Name"].astype(str).str.strip() + " " + df["Last Name"].astype(str).str.strip()
out["first_name"] = df["First Name"]
out["email"] = df["Email"]
out["title"] = df["Title"]
out["company_name"] = df["Company Name"]
out["industry"] = df["Industry"]
out["Linkedin"] = df["Person Linkedin Url"]
out["phone_number"] = df["Mobile Phone"].apply(clean_phone)
out["last_email_sent"] = df["Last Contacted"].apply(format_pretty_date)
out["email_subject"] = df["Email Subject Line"]
out["Status"] = ""   # blank - no call outcome yet for this list

out = out.sort_values("Full Name").reset_index(drop=True)

# ---- Write formatted Excel (same styling as Reach_Out_List) ----
wb = Workbook()
ws = wb.active
ws.title = "Call List"

headers = list(out.columns)
header_font = Font(name="Arial", bold=True, color="FFFFFF")
header_fill = PatternFill(start_color="305496", end_color="305496", fill_type="solid")
body_font = Font(name="Arial", size=10)

for col_idx, h in enumerate(headers, start=1):
    cell = ws.cell(row=1, column=col_idx, value=h)
    cell.font = header_font
    cell.fill = header_fill
    cell.alignment = Alignment(horizontal="center", vertical="center")

for row_idx, row in enumerate(out.itertuples(index=False), start=2):
    for col_idx, value in enumerate(row, start=1):
        if pd.isna(value):
            value = ""
        cell = ws.cell(row=row_idx, column=col_idx, value=value)
        cell.font = body_font

widths = {
    "Full Name": 20, "first_name": 14, "email": 30, "title": 30,
    "company_name": 24, "industry": 25, "Linkedin": 40, "phone_number": 16,
    "last_email_sent": 16, "email_subject": 45, "Status": 14
}
for col_idx, h in enumerate(headers, start=1):
    ws.column_dimensions[get_column_letter(col_idx)].width = widths.get(h, 18)

ws.freeze_panes = "A2"
ws.auto_filter.ref = ws.dimensions

wb.save(OUTPUT_FILE)
print(f"Saved: {OUTPUT_FILE} ({len(out)} rows)")