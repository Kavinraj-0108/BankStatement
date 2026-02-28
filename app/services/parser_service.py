"""
backend/app/services/parser_service.py

Robust multi-page PDF parser for all Indian bank statement formats.
Handles: Canara, SBI, ICICI (2 formats), Indian Bank, Axis Bank, HDFC
"""

import pdfplumber
import pandas as pd
import re
from app.utils.helpers import parse_date, clean_amount

DATE_RE = re.compile(r"^\d{2}[-/]\d{2}[-/]\d{2,4}")


def _is_date(val):
    return bool(DATE_RE.match(str(val).strip()))


def _extract_all_rows(pdf_path: str, password: str = None) -> list:
    """Extract ALL rows from ALL tables across ALL pages."""
    all_rows = []
    with pdfplumber.open(pdf_path, password=password) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            if tables:
                for table in tables:
                    for row in table:
                        if row:
                            cleaned = [str(c).strip() if c is not None else "" for c in row]
                            all_rows.append(cleaned)
    return all_rows


def _extract_text_pages(pdf_path: str, password: str = None) -> str:
    text = ""
    with pdfplumber.open(pdf_path, password=password) as pdf:
        for page in pdf.pages:
            text += (page.extract_text() or "") + "\n"
    return text.lower()


def _is_header(row: list, keywords: list) -> bool:
    row_lower = [c.lower().strip() for c in row]
    return any(kw in row_lower for kw in keywords)


# ── CANARA BANK ───────────────────────────────────────────────────────────────
# Date | Particulars | Deposits | Withdrawals | Balance

def parse_canara(pdf_path, password=None):
    rows = _extract_all_rows(pdf_path, password)
    records = []
    SKIP = ["date", "particulars", "deposits", "withdrawals", "balance",
            "sl.no", "sl no", "narration", "description", "opening balance"]
    for row in rows:
        if len(row) < 5 or _is_header(row, SKIP) or not _is_date(row[0]):
            continue
        try:
            records.append({
                "Date":        parse_date(row[0]),
                "Particulars": row[1],
                "Deposits":    clean_amount(row[2]),
                "Withdrawals": clean_amount(row[3]),
                "Balance":     clean_amount(row[4]),
            })
        except Exception:
            continue
    return pd.DataFrame(records) if records else pd.DataFrame(
        columns=["Date", "Particulars", "Deposits", "Withdrawals", "Balance"])


# ── SBI ───────────────────────────────────────────────────────────────────────
# Value Date | Post Date | Details | Ref/Cheq No | Debit | Credit | Balance

def parse_sbi(pdf_path, password=None):
    rows = _extract_all_rows(pdf_path, password)
    records = []
    SKIP = ["value date", "post date", "date", "details", "ref no", "cheq no",
            "debit", "credit", "balance", "description", "particulars"]
    for row in rows:
        if len(row) < 5 or _is_header(row, SKIP) or not _is_date(row[0]):
            continue
        try:
            if len(row) >= 7:
                records.append({
                    "Value_Date":  parse_date(row[0]),
                    "Post_Date":   parse_date(row[1]) if _is_date(row[1]) else row[1],
                    "Details":     row[2],
                    "Ref_Cheq_No": row[3],
                    "Debit":       clean_amount(row[4]),
                    "Credit":      clean_amount(row[5]),
                    "Balance":     clean_amount(row[6]),
                })
            elif len(row) == 6:
                records.append({
                    "Value_Date":  parse_date(row[0]),
                    "Post_Date":   "",
                    "Details":     row[1],
                    "Ref_Cheq_No": row[2],
                    "Debit":       clean_amount(row[3]),
                    "Credit":      clean_amount(row[4]),
                    "Balance":     clean_amount(row[5]),
                })
            elif len(row) == 5:
                records.append({
                    "Value_Date":  parse_date(row[0]),
                    "Post_Date":   "",
                    "Details":     row[1],
                    "Ref_Cheq_No": "",
                    "Debit":       clean_amount(row[2]),
                    "Credit":      clean_amount(row[3]),
                    "Balance":     clean_amount(row[4]),
                })
        except Exception:
            continue
    return pd.DataFrame(records) if records else pd.DataFrame(
        columns=["Value_Date", "Post_Date", "Details", "Ref_Cheq_No", "Debit", "Credit", "Balance"])


# ── ICICI FORMAT 1 ────────────────────────────────────────────────────────────
# S.No | Transaction Date | Cheque Number | Transaction Remarks |
# Withdrawal Amount(INR) | Deposit Amount(INR) | Balance(INR)

def parse_icici_format1(pdf_path, password=None):
    rows = _extract_all_rows(pdf_path, password)
    records = []
    SKIP = ["s.no", "sno", "transaction date", "cheque number", "transaction remarks",
            "withdrawal amount", "deposit amount", "balance", "inr", "date"]
    for row in rows:
        if len(row) < 6 or _is_header(row, SKIP):
            continue
        # Date is in column 1 (col 0 is S.No)
        if not _is_date(row[1] if len(row) > 1 else ""):
            continue
        try:
            records.append({
                "S_No":                  row[0],
                "Transaction_Date":      parse_date(row[1]),
                "Cheque_Number":         row[2],
                "Transaction_Remarks":   row[3],
                "Withdrawal_Amount_INR": clean_amount(row[4]),
                "Deposit_Amount_INR":    clean_amount(row[5]),
                "Balance_INR":           clean_amount(row[6]) if len(row) > 6 else 0.0,
            })
        except Exception:
            continue
    return pd.DataFrame(records) if records else pd.DataFrame(
        columns=["S_No", "Transaction_Date", "Cheque_Number", "Transaction_Remarks",
                 "Withdrawal_Amount_INR", "Deposit_Amount_INR", "Balance_INR"])


# ── ICICI FORMAT 2 ────────────────────────────────────────────────────────────
# DATE | MODE | PARTICULARS | DEPOSITS | WITHDRAWALS | BALANCE

def parse_icici_format2(pdf_path, password=None):
    rows = _extract_all_rows(pdf_path, password)
    records = []
    SKIP = ["date", "mode", "particulars", "deposits", "withdrawals", "balance", "description"]
    for row in rows:
        if len(row) < 5 or _is_header(row, SKIP) or not _is_date(row[0]):
            continue
        try:
            records.append({
                "Date":        parse_date(row[0]),
                "Mode":        row[1],
                "Particulars": row[2],
                "Deposits":    clean_amount(row[3]),
                "Withdrawals": clean_amount(row[4]),
                "Balance":     clean_amount(row[5]) if len(row) > 5 else 0.0,
            })
        except Exception:
            continue
    return pd.DataFrame(records) if records else pd.DataFrame(
        columns=["Date", "Mode", "Particulars", "Deposits", "Withdrawals", "Balance"])


def parse_icici(pdf_path, password=None):
    text = _extract_text_pages(pdf_path, password)
    if "mode" in text and "particulars" in text:
        df = parse_icici_format2(pdf_path, password)
        if not df.empty:
            return df
    return parse_icici_format1(pdf_path, password)


# ── INDIAN BANK ───────────────────────────────────────────────────────────────
# Date | Transaction Details | Debits | Credits | Balance

def parse_indian_bank(pdf_path, password=None):
    rows = _extract_all_rows(pdf_path, password)
    records = []
    SKIP = ["date", "transaction details", "debits", "credits", "balance",
            "particulars", "description", "narration", "debit", "credit"]
    for row in rows:
        if len(row) < 4 or _is_header(row, SKIP) or not _is_date(row[0]):
            continue
        try:
            records.append({
                "Date":                parse_date(row[0]),
                "Transaction_Details": row[1],
                "Debits":              clean_amount(row[2]),
                "Credits":             clean_amount(row[3]),
                "Balance":             clean_amount(row[4]) if len(row) > 4 else 0.0,
            })
        except Exception:
            continue
    return pd.DataFrame(records) if records else pd.DataFrame(
        columns=["Date", "Transaction_Details", "Debits", "Credits", "Balance"])


# ── AXIS BANK ─────────────────────────────────────────────────────────────────
# Tran Date | Chq No | Particulars | Debit | Credit | Balance | Init.Br

def parse_axis(pdf_path, password=None):
    rows = _extract_all_rows(pdf_path, password)
    records = []
    SKIP = ["tran date", "date", "chq no", "cheque no", "particulars",
            "debit", "credit", "balance", "init.br", "init br", "branch"]
    for row in rows:
        if len(row) < 5 or _is_header(row, SKIP) or not _is_date(row[0]):
            continue
        try:
            records.append({
                "Tran_Date":   parse_date(row[0]),
                "Chq_No":      row[1],
                "Particulars": row[2],
                "Debit":       clean_amount(row[3]),
                "Credit":      clean_amount(row[4]),
                "Balance":     clean_amount(row[5]) if len(row) > 5 else 0.0,
                "Init_Br":     row[6]               if len(row) > 6 else "",
            })
        except Exception:
            continue
    return pd.DataFrame(records) if records else pd.DataFrame(
        columns=["Tran_Date", "Chq_No", "Particulars", "Debit", "Credit", "Balance", "Init_Br"])


# ── HDFC BANK ─────────────────────────────────────────────────────────────────
# Date | Narration | Chq/Ref No | Value Date | Withdrawal | Deposit | Closing Balance

def parse_hdfc(pdf_path, password=None):
    rows = _extract_all_rows(pdf_path, password)
    records = []
    SKIP = ["date", "narration", "chq", "ref no", "value date",
            "withdrawal", "deposit", "closing balance", "balance"]
    for row in rows:
        if len(row) < 5 or _is_header(row, SKIP) or not _is_date(row[0]):
            continue
        try:
            records.append({
                "Date":            parse_date(row[0]),
                "Narration":       row[1],
                "Chq_Ref_No":      row[2]               if len(row) > 2 else "",
                "Value_Date":      parse_date(row[3])   if len(row) > 3 and _is_date(row[3]) else "",
                "Withdrawal":      clean_amount(row[4]) if len(row) > 4 else 0.0,
                "Deposit":         clean_amount(row[5]) if len(row) > 5 else 0.0,
                "Closing_Balance": clean_amount(row[6]) if len(row) > 6 else 0.0,
            })
        except Exception:
            continue
    return pd.DataFrame(records) if records else pd.DataFrame(
        columns=["Date", "Narration", "Chq_Ref_No", "Value_Date",
                 "Withdrawal", "Deposit", "Closing_Balance"])


# ── REGISTRY ──────────────────────────────────────────────────────────────────

PARSERS = {
    "canara":      parse_canara,
    "sbi":         parse_sbi,
    "icici":       parse_icici,
    "indian_bank": parse_indian_bank,
    "axis":        parse_axis,
    "hdfc":        parse_hdfc,
}


def get_parser(bank: str):
    parser = PARSERS.get(bank)
    if not parser:
        raise ValueError(
            f"No parser for '{bank}'. Supported: {list(PARSERS.keys())}"
        )
    return parser
