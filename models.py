"""
Pydantic models for Receipt and Item schemas.
"""
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


class Item(BaseModel):
    """Represents a single item from a Costco receipt."""
    id: str
    item_number: str
    name: str
    price: float
    tax_code: Optional[str] = None  # A = Tax exempt, E = Taxable
    instant_savings: Optional[float] = None
    purchase_date: datetime
    is_eligible_for_refund: bool = True
    price_drop_amount: Optional[float] = None


class Receipt(BaseModel):
    """Represents a parsed Costco receipt."""
    receipt_id: str
    store_number: str
    transaction_date: datetime
    items: List[Item]
    subtotal: float
    tax: float
    total: float
    member_number: Optional[str] = None


class ReceiptUploadResponse(BaseModel):
    """Response after uploading and parsing a receipt."""
    success: bool
    message: str
    receipt: Optional[Receipt] = None
    items_tracked: int = 0


class GoldenTicket(BaseModel):
    """Represents a generated refund pass."""
    ticket_id: str
    item_id: str
    item_name: str
    original_price: float
    current_price: float
    refund_amount: float
    expiry_date: datetime
    barcode_data: str
    pass_file_path: Optional[str] = None
    is_mock: bool = False


class GeneratePassResponse(BaseModel):
    """Response after generating a Golden Ticket pass."""
    success: bool
    message: str
    ticket: Optional[GoldenTicket] = None
