"""
Apple Wallet Pass Generator Service.
Generates .pkpass files for "Golden Ticket" refunds.
Includes mock mode when Apple certificates are not available.
"""
import os
import json
import uuid
import hashlib
from datetime import datetime, timedelta
from typing import Optional
from models import GoldenTicket, Item


class WalletService:
    """
    Service to generate Apple Wallet passes (.pkpass files).
    Falls back to mock mode if certificates are not found.
    """

    CERT_KEY_PATH = "key.pem"
    CERT_PASS_PATH = "pass.pem"
    OUTPUT_DIR = "passes"

    def __init__(self):
        self.mock_mode = self._check_mock_mode()
        self._ensure_output_dir()

    def _check_mock_mode(self) -> bool:
        """Check if Apple certificates exist. Enable mock mode if not."""
        key_exists = os.path.exists(self.CERT_KEY_PATH)
        pass_exists = os.path.exists(self.CERT_PASS_PATH)

        if not key_exists or not pass_exists:
            print("=" * 60)
            print("WARNING: Apple Certificates not found.")
            print(f"  - key.pem exists: {key_exists}")
            print(f"  - pass.pem exists: {pass_exists}")
            print("MOCK PASS GENERATION ENABLED.")
            print("=" * 60)
            return True

        print("Apple certificates found. Production mode enabled.")
        return False

    def _ensure_output_dir(self):
        """Create output directory for passes if it doesn't exist."""
        if not os.path.exists(self.OUTPUT_DIR):
            os.makedirs(self.OUTPUT_DIR)
            print(f"Created passes directory: {self.OUTPUT_DIR}")

    def generate_golden_ticket(
        self,
        item: Item,
        current_price: float
    ) -> GoldenTicket:
        """
        Generate a Golden Ticket pass for a price drop refund.

        Args:
            item: The original purchased item
            current_price: The current (lower) price

        Returns:
            GoldenTicket object with pass details
        """
        refund_amount = round(item.price - current_price, 2)

        if refund_amount <= 0:
            raise ValueError("No price drop detected. Cannot generate refund ticket.")

        ticket_id = str(uuid.uuid4())[:8].upper()
        barcode_data = self._generate_barcode_data(item, ticket_id)

        # Expiry is 30 days from purchase date (Costco's price adjustment policy)
        expiry_date = item.purchase_date + timedelta(days=30)

        if self.mock_mode:
            pass_path = self._generate_mock_pass(
                ticket_id, item, current_price, refund_amount, barcode_data
            )
        else:
            pass_path = self._generate_real_pass(
                ticket_id, item, current_price, refund_amount, barcode_data
            )

        return GoldenTicket(
            ticket_id=ticket_id,
            item_id=item.id,
            item_name=item.name,
            original_price=item.price,
            current_price=current_price,
            refund_amount=refund_amount,
            expiry_date=expiry_date,
            barcode_data=barcode_data,
            pass_file_path=pass_path,
            is_mock=self.mock_mode
        )

    def _generate_barcode_data(self, item: Item, ticket_id: str) -> str:
        """Generate barcode data string for the pass."""
        # Format: COSTCO-REFUND-{TICKET_ID}-{ITEM_NUMBER}-{AMOUNT}
        data = f"COSTCO-REFUND-{ticket_id}-{item.item_number}"
        return data

    def _generate_mock_pass(
        self,
        ticket_id: str,
        item: Item,
        current_price: float,
        refund_amount: float,
        barcode_data: str
    ) -> str:
        """
        Generate a mock pass file (JSON) for testing.
        This simulates the .pkpass structure without Apple signing.
        """
        pass_data = {
            "formatVersion": 1,
            "passTypeIdentifier": "pass.com.costco.refund.mock",
            "serialNumber": ticket_id,
            "teamIdentifier": "MOCK_TEAM",
            "organizationName": "Costco Wholesale",
            "description": "Golden Ticket - Price Adjustment Refund",
            "logoText": "COSTCO",
            "foregroundColor": "rgb(255, 255, 255)",
            "backgroundColor": "rgb(206, 32, 41)",  # Costco red
            "coupon": {
                "headerFields": [
                    {
                        "key": "refund",
                        "label": "REFUND AMOUNT",
                        "value": f"${refund_amount:.2f}"
                    }
                ],
                "primaryFields": [
                    {
                        "key": "item",
                        "label": "ITEM",
                        "value": item.name
                    }
                ],
                "secondaryFields": [
                    {
                        "key": "original",
                        "label": "Original Price",
                        "value": f"${item.price:.2f}"
                    },
                    {
                        "key": "current",
                        "label": "Sale Price",
                        "value": f"${current_price:.2f}"
                    }
                ],
                "auxiliaryFields": [
                    {
                        "key": "item_num",
                        "label": "Item #",
                        "value": item.item_number
                    },
                    {
                        "key": "expires",
                        "label": "Valid Until",
                        "value": (item.purchase_date + timedelta(days=30)).strftime("%m/%d/%Y")
                    }
                ],
                "backFields": [
                    {
                        "key": "instructions",
                        "label": "How to Redeem",
                        "value": "1. Go to any Costco Returns desk\\n2. Show this pass to the clerk\\n3. Receive your refund!"
                    }
                ]
            },
            "barcode": {
                "format": "PKBarcodeFormatCode128",
                "message": barcode_data,
                "messageEncoding": "iso-8859-1"
            }
        }

        # Save mock pass as JSON
        filename = f"golden_ticket_{ticket_id}.json"
        filepath = os.path.join(self.OUTPUT_DIR, filename)

        with open(filepath, 'w') as f:
            json.dump(pass_data, f, indent=2, default=str)

        print(f"MOCK PASS GENERATED: {filepath}")
        return filepath

    def _generate_real_pass(
        self,
        ticket_id: str,
        item: Item,
        current_price: float,
        refund_amount: float,
        barcode_data: str
    ) -> str:
        """
        Generate a real .pkpass file using py-pkpass.
        Requires valid Apple Developer certificates.
        """
        try:
            from pkpass import PKPass
        except ImportError:
            print("WARNING: pkpass not installed. Falling back to mock mode.")
            return self._generate_mock_pass(
                ticket_id, item, current_price, refund_amount, barcode_data
            )

        # Production implementation would use PKPass here
        # For now, fall back to mock
        print("WARNING: Real pass generation not fully implemented.")
        return self._generate_mock_pass(
            ticket_id, item, current_price, refund_amount, barcode_data
        )

    def get_pass(self, ticket_id: str) -> Optional[str]:
        """
        Retrieve a previously generated pass file path.

        Args:
            ticket_id: The ticket ID to look up

        Returns:
            Path to the pass file or None if not found
        """
        # Check for mock pass
        mock_path = os.path.join(self.OUTPUT_DIR, f"golden_ticket_{ticket_id}.json")
        if os.path.exists(mock_path):
            return mock_path

        # Check for real pass
        real_path = os.path.join(self.OUTPUT_DIR, f"golden_ticket_{ticket_id}.pkpass")
        if os.path.exists(real_path):
            return real_path

        return None


# Singleton instance
wallet_service = WalletService()
