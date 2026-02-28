"""
backend/app/utils/bank_detector.py
"""

from pypdf import PdfReader

BANK_SIGNATURES = {
    "canara":      ["canara bank", "canara"],
    "sbi":         ["state bank of india", "sbi"],
    "icici":       ["icici bank", "icici"],
    "indian_bank": ["indian bank"],
    "axis":        ["axis bank"],
    "hdfc":        ["hdfc bank", "hdfc"],
}


def detect_bank(pdf_path: str, password: str = None) -> str:
    try:
        reader = PdfReader(pdf_path)
        if reader.is_encrypted:
            if not password:
                raise ValueError("PDF is password-protected. Provide a password.")
            reader.decrypt(password)

        text = ""
        for page in reader.pages[:2]:
            text += (page.extract_text() or "").lower()

        for bank, keywords in BANK_SIGNATURES.items():
            if any(kw in text for kw in keywords):
                return bank

    except Exception as e:
        raise RuntimeError(f"Bank detection failed: {str(e)}")

    return "unknown"
