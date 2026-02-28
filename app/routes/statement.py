"""
backend/app/routes/statement.py
"""

import os
import shutil
import uuid
import traceback

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from typing import Optional

from app.models.schemas import ParseResponse, ErrorResponse, BankType, TransactionRecord
from app.services.parser_service import get_parser, PARSERS
from app.services.excel_service import generate_excel
from app.utils.bank_detector import detect_bank

router = APIRouter()

# Paths relative to this file → go up two levels to backend/app/
BASE_DIR    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_DIR  = os.path.join(BASE_DIR, "uploads")
OUTPUT_DIR  = os.path.join(BASE_DIR, "outputs")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# In-memory token store (use Redis in production)
_download_registry: dict = {}


# ─────────────────────────────────────────────
#  POST /upload-and-parse
# ─────────────────────────────────────────────

@router.post(
    "/upload-and-parse",
    response_model=ParseResponse,
    summary="Upload a bank statement PDF and parse it",
)
async def upload_and_parse(
    file: UploadFile = File(..., description="Bank statement PDF"),
    bank: Optional[BankType] = Form(default=BankType.auto),
    password: Optional[str] = Form(default=None),
):
    # Validate file type
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    # Save uploaded file temporarily
    upload_id = str(uuid.uuid4())
    pdf_path  = os.path.join(UPLOAD_DIR, f"{upload_id}_{file.filename}")

    try:
        with open(pdf_path, "wb") as f:
            shutil.copyfileobj(file.file, f)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

    # Detect or use specified bank
    try:
        if bank == BankType.auto or bank is None:
            detected_bank = detect_bank(pdf_path, password)
            if detected_bank == "unknown":
                raise HTTPException(
                    status_code=400,
                    detail="Could not auto-detect bank. Please select the bank manually."
                )
        else:
            detected_bank = bank.value
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Bank detection error: {str(e)}")

    # Parse PDF
    try:
        parser = get_parser(detected_bank)
        df     = parser(pdf_path, password)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Parsing failed: {str(e)}\n{traceback.format_exc()}")

    if df.empty:
        raise HTTPException(
            status_code=422,
            detail="No transactions extracted. Check the PDF format or password."
        )

    # Compute summary
    debit_col  = next((c for c in df.columns if any(k in c.lower() for k in ["debit", "withdrawal"])), None)
    credit_col = next((c for c in df.columns if any(k in c.lower() for k in ["credit", "deposit"])),   None)
    bal_col    = next((c for c in df.columns if "balance" in c.lower()),                                None)

    summary = {
        "total_transactions": len(df),
        "total_debits":       float(df[debit_col].sum())  if debit_col  else 0.0,
        "total_credits":      float(df[credit_col].sum()) if credit_col else 0.0,
        "opening_balance":    float(df[bal_col].iloc[0])  if bal_col    else 0.0,
        "closing_balance":    float(df[bal_col].iloc[-1]) if bal_col    else 0.0,
    }

    # Generate Excel
    try:
        token, filename, filepath = generate_excel(df, detected_bank, summary, OUTPUT_DIR)
        _download_registry[token] = filepath
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Excel generation failed: {str(e)}")

    # Build transaction list for response
    date_col = next((c for c in df.columns if "date" in c.lower()), None)
    part_col = next((c for c in df.columns if any(k in c.lower() for k in ["particulars", "details", "narration", "remarks"])), None)

    known_cols  = {date_col, part_col, debit_col, credit_col, bal_col} - {None}
    extra_cols  = [c for c in df.columns if c not in known_cols]

    transactions = []
    for _, row in df.iterrows():
        transactions.append(TransactionRecord(
            date        = str(row[date_col])   if date_col  else None,
            particulars = str(row[part_col])   if part_col  else None,
            debit       = float(row[debit_col])  if debit_col  else None,
            credit      = float(row[credit_col]) if credit_col else None,
            balance     = float(row[bal_col])    if bal_col    else None,
            extra       = {c: str(row[c]) for c in extra_cols},
        ))

    return ParseResponse(
        success=True,
        bank_detected=detected_bank,
        download_token=token,
        transactions=transactions,
        **summary,
    )


# ─────────────────────────────────────────────
#  GET /download/{token}
# ─────────────────────────────────────────────

@router.get("/download/{token}", summary="Download parsed Excel file")
def download_excel(token: str):
    filepath = _download_registry.get(token)
    if not filepath or not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="File not found or token expired.")

    return FileResponse(
        path=filepath,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=os.path.basename(filepath),
        headers={"Content-Disposition": f'attachment; filename="{os.path.basename(filepath)}"'},
    )


# ─────────────────────────────────────────────
#  GET /banks
# ─────────────────────────────────────────────

@router.get("/banks", summary="List supported banks")
def list_banks():
    return {
        "supported_banks": list(PARSERS.keys()),
        "auto_detection": True,
    }
