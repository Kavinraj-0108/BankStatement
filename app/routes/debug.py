"""
backend/app/routes/debug.py
DEBUG ONLY - shows raw extracted rows from any PDF
Remove this file in production.
"""

import pdfplumber
import os
import shutil
import uuid

from fastapi import APIRouter, UploadFile, File, Form
from typing import Optional

router = APIRouter()

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/debug-pdf", summary="See raw extracted rows from PDF (debug only)")
async def debug_pdf(
    file: UploadFile = File(...),
    password: Optional[str] = Form(default=None),
):
    # Save file
    uid      = str(uuid.uuid4())
    pdf_path = os.path.join(UPLOAD_DIR, f"{uid}_{file.filename}")
    with open(pdf_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    result = {"pages": []}

    try:
        with pdfplumber.open(pdf_path, password=password) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                page_info = {
                    "page_number": page_num,
                    "raw_text_first_300_chars": (page.extract_text() or "")[:300],
                    "tables": []
                }

                tables = page.extract_tables()
                if tables:
                    for t_idx, table in enumerate(tables):
                        table_info = {
                            "table_index": t_idx,
                            "row_count": len(table),
                            "rows": []
                        }
                        for r_idx, row in enumerate(table[:10]):  # first 10 rows per table
                            table_info["rows"].append({
                                "row_index": r_idx,
                                "col_count": len(row) if row else 0,
                                "values": [str(c) if c is not None else "NULL" for c in (row or [])]
                            })
                        page_info["tables"].append(table_info)
                else:
                    page_info["tables"] = "NO TABLES FOUND ON THIS PAGE"

                result["pages"].append(page_info)

    except Exception as e:
        return {"error": str(e)}
    finally:
        if os.path.exists(pdf_path):
            os.remove(pdf_path)

    return result
