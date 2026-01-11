"""
Costco Price Drop & Golden Ticket API

FastAPI backend for receipt scanning, price tracking, and refund pass generation.
"""
import os
import uuid
import shutil
from datetime import datetime
from typing import Dict, Optional
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import FileResponse, JSONResponse

from models import (
    Receipt,
    Item,
    ReceiptUploadResponse,
    GeneratePassResponse,
    GoldenTicket
)
from services.ocr import ocr_service
from services.wallet import wallet_service


app = FastAPI(
    title="Costco Golden Ticket API",
    description="API for tracking Costco purchases and generating refund passes",
    version="1.0.0"
)

# In-memory storage for MVP (would use database in production)
receipts_db: Dict[str, Receipt] = {}
items_db: Dict[str, Item] = {}
tickets_db: Dict[str, GoldenTicket] = {}

# Upload directory for receipt images
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "status": "running",
        "service": "Costco Golden Ticket API",
        "version": "1.0.0",
        "mock_mode": {
            "ocr": not ocr_service.tesseract_available,
            "wallet": wallet_service.mock_mode
        }
    }


@app.post("/upload-receipt", response_model=ReceiptUploadResponse)
async def upload_receipt(file: UploadFile = File(...)):
    """
    Upload and process a Costco receipt image.

    The receipt will be parsed using OCR and items will be tracked
    for price drops over the next 30 days.

    Args:
        file: Receipt image file (JPEG, PNG)

    Returns:
        ReceiptUploadResponse with parsed receipt data
    """
    # Validate file type
    allowed_types = ["image/jpeg", "image/png", "image/jpg"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {allowed_types}"
        )

    # Save uploaded file
    file_id = str(uuid.uuid4())
    file_ext = os.path.splitext(file.filename)[1] if file.filename else ".jpg"
    file_path = os.path.join(UPLOAD_DIR, f"{file_id}{file_ext}")

    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to save file: {str(e)}"
        )

    # Process receipt with OCR
    receipt = ocr_service.extract_from_image(file_path)

    if receipt is None:
        return ReceiptUploadResponse(
            success=False,
            message="Failed to parse receipt. Please try again with a clearer image.",
            receipt=None,
            items_tracked=0
        )

    # Store receipt and items
    receipts_db[receipt.receipt_id] = receipt
    for item in receipt.items:
        items_db[item.id] = item

    return ReceiptUploadResponse(
        success=True,
        message=f"Receipt processed successfully. Tracking {len(receipt.items)} items for price drops.",
        receipt=receipt,
        items_tracked=len(receipt.items)
    )


@app.get("/items")
async def list_items():
    """
    List all tracked items.

    Returns:
        List of all items being tracked for price drops
    """
    return {
        "items": list(items_db.values()),
        "total": len(items_db)
    }


@app.get("/items/{item_id}")
async def get_item(item_id: str):
    """
    Get details for a specific tracked item.

    Args:
        item_id: The item ID

    Returns:
        Item details
    """
    if item_id not in items_db:
        raise HTTPException(status_code=404, detail="Item not found")

    return items_db[item_id]


@app.post("/generate-pass/{item_id}", response_model=GeneratePassResponse)
async def generate_pass(item_id: str, current_price: float):
    """
    Generate a Golden Ticket pass for a price drop refund.

    Args:
        item_id: The ID of the item with a price drop
        current_price: The current (lower) price of the item

    Returns:
        GeneratePassResponse with the generated ticket
    """
    # Find the item
    if item_id not in items_db:
        raise HTTPException(status_code=404, detail="Item not found")

    item = items_db[item_id]

    # Validate price drop
    if current_price >= item.price:
        raise HTTPException(
            status_code=400,
            detail=f"Current price (${current_price}) must be lower than original price (${item.price})"
        )

    # Check eligibility
    if not item.is_eligible_for_refund:
        raise HTTPException(
            status_code=400,
            detail="This item is not eligible for price adjustment refund"
        )

    # Check if within 30-day window
    days_since_purchase = (datetime.now() - item.purchase_date).days
    if days_since_purchase > 30:
        raise HTTPException(
            status_code=400,
            detail=f"Item purchased {days_since_purchase} days ago. Price adjustment only valid within 30 days."
        )

    # Generate the Golden Ticket
    try:
        ticket = wallet_service.generate_golden_ticket(item, current_price)
        tickets_db[ticket.ticket_id] = ticket

        return GeneratePassResponse(
            success=True,
            message=f"Golden Ticket generated! Refund amount: ${ticket.refund_amount:.2f}",
            ticket=ticket
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate pass: {str(e)}"
        )


@app.get("/tickets")
async def list_tickets():
    """
    List all generated Golden Tickets.

    Returns:
        List of all generated tickets
    """
    return {
        "tickets": list(tickets_db.values()),
        "total": len(tickets_db)
    }


@app.get("/tickets/{ticket_id}")
async def get_ticket(ticket_id: str):
    """
    Get details for a specific Golden Ticket.

    Args:
        ticket_id: The ticket ID

    Returns:
        Ticket details
    """
    if ticket_id not in tickets_db:
        raise HTTPException(status_code=404, detail="Ticket not found")

    return tickets_db[ticket_id]


@app.get("/download-pass/{ticket_id}")
async def download_pass(ticket_id: str):
    """
    Download the pass file for a Golden Ticket.

    Args:
        ticket_id: The ticket ID

    Returns:
        Pass file (JSON for mock, .pkpass for production)
    """
    # Check tickets DB
    if ticket_id not in tickets_db:
        raise HTTPException(status_code=404, detail="Ticket not found")

    ticket = tickets_db[ticket_id]

    if not ticket.pass_file_path or not os.path.exists(ticket.pass_file_path):
        raise HTTPException(status_code=404, detail="Pass file not found")

    # Determine media type
    if ticket.pass_file_path.endswith(".json"):
        media_type = "application/json"
    else:
        media_type = "application/vnd.apple.pkpass"

    return FileResponse(
        path=ticket.pass_file_path,
        media_type=media_type,
        filename=os.path.basename(ticket.pass_file_path)
    )


@app.post("/simulate-price-drop/{item_id}")
async def simulate_price_drop(item_id: str, new_price: float):
    """
    Simulate a price drop for testing purposes.
    In production, this would be handled by the price monitoring service.

    Args:
        item_id: The item ID
        new_price: The new (lower) price

    Returns:
        Updated item with price drop information
    """
    if item_id not in items_db:
        raise HTTPException(status_code=404, detail="Item not found")

    item = items_db[item_id]

    if new_price >= item.price:
        raise HTTPException(
            status_code=400,
            detail="New price must be lower than original price"
        )

    # Update item with price drop info
    item.price_drop_amount = round(item.price - new_price, 2)

    return {
        "message": f"Price drop simulated! {item.name} dropped by ${item.price_drop_amount:.2f}",
        "item": item,
        "action": f"Generate a Golden Ticket at: POST /generate-pass/{item_id}?current_price={new_price}"
    }


if __name__ == "__main__":
    import uvicorn
    print("Starting Costco Golden Ticket API...")
    print("Documentation available at: http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000)
