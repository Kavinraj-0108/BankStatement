"""
backend/app/main.py

RUN COMMAND (from inside the 'backend' folder):
    uvicorn app.main:app --reload --port 8000
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes import statement               # ← app. prefix required

app = FastAPI(
    title="Bank Statement Parser API",
    description="Upload Indian bank statement PDFs → Parse → Download Excel",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(statement.router, prefix="/api/v1", tags=["Statement"])


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "message": "Bank Statement Parser API is running"}


@app.get("/health", tags=["Health"])
def health():
    return {"status": "healthy"}
