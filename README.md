# Costco Price Drop & Golden Ticket App

A backend API for tracking Costco purchases, monitoring price drops, and generating Apple Wallet "Golden Tickets" for refunds.

## User Flow

1. **Purchase** - User buys items at Costco
2. **Scan** - User opens app and snaps a photo of the receipt
3. **Monitor** - App tracks those items for 30 days (Costco's price adjustment window)
4. **Alert** - Price drop detected! (e.g., "Dyson Vacuum" dropped $50)
5. **Action** - User clicks notification, app generates a "Golden Ticket" (Apple Wallet Pass)
6. **Redemption** - User shows pass at Returns desk, clerk scans barcode, refund issued!

## Tech Stack

- **Backend:** Python + FastAPI
- **OCR:** Donut (mocked for MVP)
- **Wallet:** py-pkpass (mock mode when certificates unavailable)

## Installation

### Prerequisites

- Python 3.10 or higher
- Windows: Ensure execution policy is set:
  ```powershell
  Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
  ```

### Setup

1. **Create a virtual environment:**
   ```bash
   python -m venv venv
   ```

2. **Activate the virtual environment:**

   Windows (PowerShell):
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```

   Windows (CMD):
   ```cmd
   venv\Scripts\activate.bat
   ```

   Linux/Mac:
   ```bash
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

## Running the Server

```bash
python main.py
```

Or using uvicorn directly:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at: `http://localhost:8000`

Interactive docs (Swagger UI): `http://localhost:8000/docs`

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Health check |
| POST | `/upload-receipt` | Upload and parse a receipt image |
| GET | `/items` | List all tracked items |
| GET | `/items/{item_id}` | Get specific item details |
| POST | `/generate-pass/{item_id}?current_price=X` | Generate a Golden Ticket |
| GET | `/tickets` | List all generated tickets |
| GET | `/tickets/{ticket_id}` | Get specific ticket details |
| GET | `/download-pass/{ticket_id}` | Download the pass file |
| POST | `/simulate-price-drop/{item_id}?new_price=X` | Simulate a price drop (testing) |

## Testing Guide

### 1. Start the Server

```bash
python main.py
```

### 2. Upload a Test Receipt

Save any image as `test_receipt.jpg` in your project folder, then run:

```bash
curl -X POST "http://localhost:8000/upload-receipt" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@test_receipt.jpg"
```

**Windows PowerShell:**
```powershell
$response = Invoke-RestMethod -Uri "http://localhost:8000/upload-receipt" -Method Post -InFile "test_receipt.jpg" -ContentType "multipart/form-data"
$response | ConvertTo-Json
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Receipt processed successfully. Tracking 4 items for price drops.",
  "receipt": { ... },
  "items_tracked": 4
}
```

### 3. List Tracked Items

```bash
curl "http://localhost:8000/items"
```

**Windows PowerShell:**
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/items"
```

### 4. Simulate a Price Drop

Get an item ID from the previous response, then:

```bash
curl -X POST "http://localhost:8000/simulate-price-drop/{item_id}?new_price=499.99"
```

**Windows PowerShell:**
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/simulate-price-drop/{item_id}?new_price=499.99" -Method Post
```

### 5. Generate a Golden Ticket

```bash
curl -X POST "http://localhost:8000/generate-pass/{item_id}?current_price=499.99"
```

**Windows PowerShell:**
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/generate-pass/{item_id}?current_price=499.99" -Method Post
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Golden Ticket generated! Refund amount: $50.00",
  "ticket": {
    "ticket_id": "ABC12345",
    "item_name": "DYSON V15 VACUUM",
    "original_price": 549.99,
    "current_price": 499.99,
    "refund_amount": 50.0,
    "is_mock": true,
    ...
  }
}
```

### 6. Download the Pass

```bash
curl -O "http://localhost:8000/download-pass/{ticket_id}"
```

## Mock Mode

The app runs in **mock mode** by default:

- **OCR:** Generates sample receipt data instead of processing images
- **Wallet:** Creates JSON files instead of signed .pkpass files

To enable production mode for Apple Wallet passes, add your certificates:
- `key.pem` - Your private key
- `pass.pem` - Your pass certificate

## Project Structure

```
costco-refund-app/
├── main.py              # FastAPI entry point
├── models.py            # Pydantic schemas
├── requirements.txt     # Dependencies
├── README.md            # This file
├── design.md            # Design document
├── services/
│   ├── __init__.py
│   ├── ocr.py           # Receipt OCR service
│   └── wallet.py        # Apple Wallet pass generator
├── uploads/             # Uploaded receipt images (auto-created)
└── passes/              # Generated pass files (auto-created)
```

## License

MIT
