"""
backend/app/models/schemas.py
"""

from pydantic import BaseModel
from typing import Optional, List
from enum import Enum


class BankType(str, Enum):
    canara      = "canara"
    sbi         = "sbi"
    icici       = "icici"
    indian_bank = "indian_bank"
    axis        = "axis"
    hdfc        = "hdfc"
    auto        = "auto"


class TransactionRecord(BaseModel):
    date:        Optional[str]   = None
    particulars: Optional[str]   = None
    debit:       Optional[float] = None
    credit:      Optional[float] = None
    balance:     Optional[float] = None
    extra:       Optional[dict]  = {}


class ParseResponse(BaseModel):
    success:            bool
    bank_detected:      str
    total_transactions: int
    opening_balance:    Optional[float]
    closing_balance:    Optional[float]
    total_debits:       Optional[float]
    total_credits:      Optional[float]
    download_token:     str
    transactions:       List[TransactionRecord]


class ErrorResponse(BaseModel):
    success: bool = False
    error:   str
    detail:  Optional[str] = None
