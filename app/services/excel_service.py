"""
backend/app/services/excel_service.py
Generates a styled, multi-sheet Excel from parsed bank data.
Sheet 1: Summary   |   Sheet 2: All Transactions (exact columns per bank)
"""

import pandas as pd
import os
import uuid
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Bank-specific column display names (header row in Excel)
COLUMN_LABELS = {
    "canara": {
        "Date": "Date",
        "Particulars": "Particulars",
        "Deposits": "Deposits",
        "Withdrawals": "Withdrawals",
        "Balance": "Balance",
    },
    "sbi": {
        "Value_Date":  "Value Date",
        "Post_Date":   "Post Date",
        "Details":     "Details",
        "Ref_Cheq_No": "Ref No / Cheq No",
        "Debit":       "Debit",
        "Credit":      "Credit",
        "Balance":     "Balance",
    },
    "icici": {
        # Format 1
        "S_No":                  "S.No",
        "Transaction_Date":      "Transaction Date",
        "Cheque_Number":         "Cheque Number",
        "Transaction_Remarks":   "Transaction Remarks",
        "Withdrawal_Amount_INR": "Withdrawal Amount (INR)",
        "Deposit_Amount_INR":    "Deposit Amount (INR)",
        "Balance_INR":           "Balance (INR)",
        # Format 2
        "Date":        "Date",
        "Mode":        "Mode",
        "Particulars": "Particulars",
        "Deposits":    "Deposits",
        "Withdrawals": "Withdrawals",
        "Balance":     "Balance",
    },
    "indian_bank": {
        "Date":                "Date",
        "Transaction_Details": "Transaction Details",
        "Debits":              "Debits",
        "Credits":             "Credits",
        "Balance":             "Balance",
    },
    "axis": {
        "Tran_Date":   "Tran Date",
        "Chq_No":      "Chq No",
        "Particulars": "Particulars",
        "Debit":       "Debit",
        "Credit":      "Credit",
        "Balance":     "Balance",
        "Init_Br":     "Init.Br",
    },
    "hdfc": {
        "Date":            "Date",
        "Narration":       "Narration",
        "Chq_Ref_No":      "Chq/Ref No",
        "Value_Date":      "Value Date",
        "Withdrawal":      "Withdrawal Amt (INR)",
        "Deposit":         "Deposit Amt (INR)",
        "Closing_Balance": "Closing Balance (INR)",
    },
}

# Columns that are DEBIT (highlighted red) per bank
DEBIT_COLUMNS = {
    "canara":      ["Withdrawals"],
    "sbi":         ["Debit"],
    "icici":       ["Withdrawal_Amount_INR", "Withdrawals"],
    "indian_bank": ["Debits"],
    "axis":        ["Debit"],
    "hdfc":        ["Withdrawal"],
}

# Columns that are CREDIT (highlighted green) per bank
CREDIT_COLUMNS = {
    "canara":      ["Deposits"],
    "sbi":         ["Credit"],
    "icici":       ["Deposit_Amount_INR", "Deposits"],
    "indian_bank": ["Credits"],
    "axis":        ["Credit"],
    "hdfc":        ["Deposit"],
}

# Bank header colors
BANK_COLORS = {
    "canara":      "1B5E20",   # dark green
    "sbi":         "1A237E",   # dark blue
    "icici":       "B71C1C",   # dark red
    "indian_bank": "4A148C",   # dark purple
    "axis":        "E65100",   # dark orange
    "hdfc":        "006064",   # dark teal
    "default":     "2E75B6",
}


def generate_excel(df: pd.DataFrame, bank: str, summary: dict, output_dir: str) -> tuple:
    """
    Creates styled Excel with:
      - Sheet 1: Summary
      - Sheet 2: Transactions (exact columns for each bank)
    Returns (token, filename, filepath)
    """
    os.makedirs(output_dir, exist_ok=True)

    token    = str(uuid.uuid4())
    filename = f"{bank}_statement_{token[:8]}.xlsx"
    filepath = os.path.join(output_dir, filename)

    # Rename DataFrame columns to display-friendly names
    label_map = COLUMN_LABELS.get(bank, {})
    df_display = df.rename(columns=label_map)

    header_color = BANK_COLORS.get(bank, BANK_COLORS["default"])

    with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
        # ── Sheet 1: Summary ──────────────────────────────
        summary_data = {
            "Field": [
                "Bank",
                "Total Transactions",
                "Opening Balance",
                "Closing Balance",
                "Total Debits / Withdrawals",
                "Total Credits / Deposits",
            ],
            "Value": [
                bank.replace("_", " ").upper(),
                summary.get("total_transactions", 0),
                f"{summary.get('opening_balance', 0):,.2f}",
                f"{summary.get('closing_balance', 0):,.2f}",
                f"{summary.get('total_debits', 0):,.2f}",
                f"{summary.get('total_credits', 0):,.2f}",
            ],
        }
        pd.DataFrame(summary_data).to_excel(writer, sheet_name="Summary", index=False)

        # ── Sheet 2: Transactions ─────────────────────────
        df_display.to_excel(writer, sheet_name="Transactions", index=False)

    # ── Apply styles ──────────────────────────────────────
    wb = load_workbook(filepath)
    _style_sheet(wb["Summary"],      header_color="37474F", row_color="ECEFF1")
    _style_sheet(wb["Transactions"], header_color=header_color, row_color="F5F5F5")
    _highlight_amounts(
        wb["Transactions"],
        df_display.columns.tolist(),
        [label_map.get(c, c) for c in DEBIT_COLUMNS.get(bank, [])],
        [label_map.get(c, c) for c in CREDIT_COLUMNS.get(bank, [])],
    )
    wb.save(filepath)

    return token, filename, filepath


def _style_sheet(ws, header_color="2E75B6", row_color="F5F5F5"):
    thin   = Side(style="thin", color="BDBDBD")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    # Header row
    for cell in ws[1]:
        cell.font      = Font(bold=True, color="FFFFFF", size=10)
        cell.fill      = PatternFill("solid", fgColor=header_color)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border    = border

    ws.row_dimensions[1].height = 30

    # Data rows
    alt_fill = PatternFill("solid", fgColor=row_color)
    for row_idx, row in enumerate(ws.iter_rows(min_row=2), start=2):
        for cell in row:
            cell.border    = border
            cell.alignment = Alignment(vertical="center")
            if row_idx % 2 == 0:
                cell.fill = alt_fill

    # Auto-fit column widths
    for col in ws.columns:
        max_len = max((len(str(c.value or "")) for c in col), default=8)
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(max_len + 4, 45)

    ws.freeze_panes = "A2"


def _highlight_amounts(ws, all_cols, debit_cols, credit_cols):
    """
    Color debit amount cells red, credit cells green.
    """
    debit_fill  = PatternFill("solid", fgColor="FFEBEE")
    credit_fill = PatternFill("solid", fgColor="E8F5E9")
    debit_font  = Font(color="C62828", bold=True)
    credit_font = Font(color="2E7D32", bold=True)

    headers = [str(c.value or "").strip() for c in ws[1]]

    debit_col_idxs  = [i + 1 for i, h in enumerate(headers) if h in debit_cols]
    credit_col_idxs = [i + 1 for i, h in enumerate(headers) if h in credit_cols]

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            try:
                val = float(str(cell.value or "0").replace(",", ""))
            except (ValueError, TypeError):
                continue
            if cell.column in debit_col_idxs and val > 0:
                cell.fill = debit_fill
                cell.font = debit_font
            elif cell.column in credit_col_idxs and val > 0:
                cell.fill = credit_fill
                cell.font = credit_font
