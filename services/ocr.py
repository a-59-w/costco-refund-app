"""
OCR Service for extracting item data from Costco receipts.
Uses Tesseract OCR with regex-based parsing.
"""
import re
import os
import uuid
from datetime import datetime
from typing import List, Optional, Tuple

try:
    import pytesseract
    from PIL import Image
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False

from models import Item, Receipt


class OCRService:
    """
    OCR service that extracts item information from receipt images.
    Uses Tesseract OCR for text extraction and regex for parsing.
    """

    # Regex pattern to match Costco receipt line items
    # Format: ITEM_NUMBER ITEM_NAME PRICE [TAX_CODE]
    # Costco items typically have 6-7 digit item numbers
    # Handles OCR variations like missing decimals, merged text
    ITEM_PATTERN = re.compile(
        r'[1I]?(\d{6,7})\s*([A-Z][A-Z0-9\s]{3,30}?)\s*(\d{1,4})[\.,]?(\d{2})\s*[.,]?\s*([AE])?',
        re.IGNORECASE
    )

    # Pattern for prices that OCR might merge (e.g., "89999" should be "899.99")
    PRICE_CLEANUP = re.compile(r'(\d+)(\d{2})$')

    # Alternative pattern - more lenient for OCR errors
    ITEM_PATTERN_ALT = re.compile(
        r'(\d{6,7})\s+(.+?)\s+(\d+)[.,](\d{2})',
        re.IGNORECASE
    )

    # Pattern for instant savings
    SAVINGS_PATTERN = re.compile(
        r'INSTANT\s+SAVINGS?\s*[-]?\s*\$?(\d+\.\d{2})',
        re.IGNORECASE
    )

    # Pattern for store number
    STORE_PATTERN = re.compile(r'COSTCO\s*(?:WHOLESALE)?\s*#?\s*(\d{3,4})', re.IGNORECASE)

    # Pattern for total
    TOTAL_PATTERN = re.compile(r'(?:TOTAL|BALANCE)\s*\$?\s*(\d+\.\d{2})', re.IGNORECASE)

    # Pattern for subtotal
    SUBTOTAL_PATTERN = re.compile(r'SUBTOTAL\s*\$?\s*(\d+\.\d{2})', re.IGNORECASE)

    # Pattern for tax
    TAX_PATTERN = re.compile(r'TAX\s*\$?\s*(\d+\.\d{2})', re.IGNORECASE)

    # Pattern for member number
    MEMBER_PATTERN = re.compile(r'MEMBER\s*#?\s*(\d{10,12})', re.IGNORECASE)

    # Pattern for date
    DATE_PATTERN = re.compile(r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})')

    def __init__(self):
        self.tesseract_available = self._check_tesseract()
        if self.tesseract_available:
            print("OCR Service initialized with Tesseract")
        else:
            print("WARNING: Tesseract not available. OCR will use mock mode.")

    def _check_tesseract(self) -> bool:
        """Check if Tesseract OCR is available."""
        if not TESSERACT_AVAILABLE:
            return False

        try:
            # Try common Windows installation paths
            tesseract_paths = [
                r'C:\Program Files\Tesseract-OCR\tesseract.exe',
                r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
                r'C:\Users\andyw\AppData\Local\Tesseract-OCR\tesseract.exe',
            ]

            for path in tesseract_paths:
                if os.path.exists(path):
                    pytesseract.pytesseract.tesseract_cmd = path
                    return True

            # Try default (if in PATH)
            pytesseract.get_tesseract_version()
            return True
        except Exception:
            return False

    def extract_from_image(self, image_path: str) -> Optional[Receipt]:
        """
        Extract receipt data from an image file.

        Args:
            image_path: Path to the receipt image

        Returns:
            Parsed Receipt object or None if extraction fails
        """
        if not os.path.exists(image_path):
            print(f"WARNING: Image file not found: {image_path}")
            return None

        if not self.tesseract_available:
            print("Tesseract not available, using mock extraction")
            return self._mock_extract(image_path)

        return self._tesseract_extract(image_path)

    def _tesseract_extract(self, image_path: str) -> Optional[Receipt]:
        """
        Extract receipt data using Tesseract OCR.
        """
        try:
            print(f"Processing image with Tesseract: {image_path}")

            # Open and preprocess image
            image = Image.open(image_path)

            # Convert to grayscale for better OCR
            if image.mode != 'L':
                image = image.convert('L')

            # Extract text using Tesseract
            raw_text = pytesseract.image_to_string(image, config='--psm 6')

            print(f"Extracted text:\n{'-'*40}\n{raw_text}\n{'-'*40}")

            # Parse the extracted text
            items, metadata = self.parse_text(raw_text)

            if not items:
                print("WARNING: No items found in receipt. Returning partial result.")

            # Build receipt object
            subtotal = metadata.get("subtotal") or sum(item.price for item in items)
            tax = metadata.get("tax") or round(subtotal * 0.0825, 2)
            total = metadata.get("total") or round(subtotal + tax, 2)

            # Parse date if found
            transaction_date = datetime.now()
            if metadata.get("date"):
                try:
                    # Try common date formats
                    for fmt in ['%m/%d/%Y', '%m-%d-%Y', '%m/%d/%y', '%m-%d-%y']:
                        try:
                            transaction_date = datetime.strptime(metadata["date"], fmt)
                            break
                        except ValueError:
                            continue
                except Exception:
                    pass

            return Receipt(
                receipt_id=str(uuid.uuid4()),
                store_number=metadata.get("store_number") or "Unknown",
                transaction_date=transaction_date,
                items=items,
                subtotal=subtotal,
                tax=tax,
                total=total,
                member_number=metadata.get("member_number")
            )

        except Exception as e:
            print(f"ERROR during OCR extraction: {e}")
            return None

    def _mock_extract(self, image_path: str) -> Receipt:
        """
        Generate mock receipt data for testing.
        Used when Tesseract is not available.
        """
        print(f"MOCK MODE: Generating sample receipt data for {image_path}")

        mock_items = [
            Item(
                id=str(uuid.uuid4()),
                item_number="1234567",
                name="DYSON V15 VACUUM",
                price=549.99,
                tax_code="A",
                instant_savings=50.00,
                purchase_date=datetime.now(),
                is_eligible_for_refund=True
            ),
            Item(
                id=str(uuid.uuid4()),
                item_number="9876543",
                name="KS OLIVE OIL 2L",
                price=19.99,
                tax_code="E",
                instant_savings=None,
                purchase_date=datetime.now(),
                is_eligible_for_refund=True
            ),
            Item(
                id=str(uuid.uuid4()),
                item_number="5555555",
                name="BOUNTY PAPER TOWELS",
                price=24.99,
                tax_code="A",
                instant_savings=5.00,
                purchase_date=datetime.now(),
                is_eligible_for_refund=True
            ),
        ]

        subtotal = sum(item.price for item in mock_items)
        tax = round(subtotal * 0.0825, 2)

        return Receipt(
            receipt_id=str(uuid.uuid4()),
            store_number="123",
            transaction_date=datetime.now(),
            items=mock_items,
            subtotal=subtotal,
            tax=tax,
            total=round(subtotal + tax, 2),
            member_number="111222333444"
        )

    def parse_text(self, raw_text: str) -> Tuple[List[Item], dict]:
        """
        Parse raw OCR text output into structured data.

        Args:
            raw_text: Raw text from OCR

        Returns:
            Tuple of (list of Items, metadata dict)
        """
        items = []
        metadata = {
            "store_number": None,
            "total": None,
            "subtotal": None,
            "tax": None,
            "member_number": None,
            "date": None
        }

        # Extract store number
        store_match = self.STORE_PATTERN.search(raw_text)
        if store_match:
            metadata["store_number"] = store_match.group(1)

        # Extract total
        total_match = self.TOTAL_PATTERN.search(raw_text)
        if total_match:
            metadata["total"] = float(total_match.group(1))

        # Extract subtotal
        subtotal_match = self.SUBTOTAL_PATTERN.search(raw_text)
        if subtotal_match:
            metadata["subtotal"] = float(subtotal_match.group(1))

        # Extract tax
        tax_match = self.TAX_PATTERN.search(raw_text)
        if tax_match:
            metadata["tax"] = float(tax_match.group(1))

        # Extract member number
        member_match = self.MEMBER_PATTERN.search(raw_text)
        if member_match:
            metadata["member_number"] = member_match.group(1)

        # Extract date
        date_match = self.DATE_PATTERN.search(raw_text)
        if date_match:
            metadata["date"] = date_match.group(1)

        # Extract line items - try primary pattern first
        # Pattern groups: item_number, name, price_dollars, price_cents, tax_code
        for match in self.ITEM_PATTERN.finditer(raw_text):
            item_number, name, price_dollars, price_cents, tax_code = match.groups()

            # Skip if this looks like a total/subtotal line
            name_clean = name.strip().upper()
            if any(skip in name_clean for skip in ['SUBTOTAL', 'TOTAL', 'TAX', 'BALANCE']):
                continue

            # Construct price from dollars and cents
            price = float(f"{price_dollars}.{price_cents}")

            # Check if there's a savings line near this item
            try:
                savings_match = self.SAVINGS_PATTERN.search(raw_text, max(0, match.start() - 100), match.end() + 100)
                savings = float(savings_match.group(1)) if savings_match else None
            except:
                savings = None

            items.append(Item(
                id=str(uuid.uuid4()),
                item_number=item_number.strip(),
                name=name_clean,
                price=price,
                tax_code=tax_code.strip() if tax_code else None,
                instant_savings=savings,
                purchase_date=datetime.now(),
                is_eligible_for_refund=True
            ))

        # If no items found with primary pattern, try alternative
        if not items:
            for match in self.ITEM_PATTERN_ALT.finditer(raw_text):
                item_number, name, price_dollars, price_cents = match.groups()
                price = float(f"{price_dollars}.{price_cents}")
                items.append(Item(
                    id=str(uuid.uuid4()),
                    item_number=item_number.strip(),
                    name=name.strip().upper(),
                    price=price,
                    tax_code=None,
                    purchase_date=datetime.now(),
                    is_eligible_for_refund=True
                ))

        return items, metadata


# Singleton instance
ocr_service = OCRService()
