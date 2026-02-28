"""
test_pdf.py  — Run this from inside the 'backend' folder
Usage:  python test_pdf.py "path\to\your\statement.pdf"
        python test_pdf.py "path\to\your\statement.pdf" yourpassword
"""

import sys
import pdfplumber
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def test_pdf(pdf_path, password=None):
    print(f"\n{'='*60}")
    print(f"PDF: {pdf_path}")
    print(f"{'='*60}\n")

    print(f"Opening PDF: {pdf_path}")
    with pdfplumber.open(pdf_path, password=password) as pdf:
        print(f"Total pages: {len(pdf.pages)}\n")

        for page_num, page in enumerate(pdf.pages, start=1):
            print(f"\n{'─'*50}")
            print(f"PAGE {page_num}")
            print(f"{'─'*50}")

            # Show raw text (first 400 chars)
            text = page.extract_text() or ""
            print(f"\n[RAW TEXT - first 400 chars]:\n{text[:400]}\n")

            # Show all tables
            tables = page.extract_tables()
            if not tables:
                print("[NO TABLES FOUND ON THIS PAGE]")
                continue

            for t_idx, table in enumerate(tables):
                print(f"\n[TABLE {t_idx+1}] — {len(table)} rows")
                print(f"{'─'*40}")
                for r_idx, row in enumerate(table):
                    if row:
                        cleaned = [str(c).strip() if c else "NULL" for c in row]
                        print(f"  Row {r_idx:3d} | cols={len(cleaned):2d} | {cleaned}")
                    if r_idx >= 15:  # show first 15 rows per table
                        print(f"  ... ({len(table) - 15} more rows)")
                        break

    print(f"\n{'='*60}")
    print("DONE")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_pdf.py <pdf_path> [password]")
        sys.exit(1)

    path = sys.argv[1]
    pwd  = sys.argv[2] if len(sys.argv) > 2 else None
    test_pdf(path, pwd)
