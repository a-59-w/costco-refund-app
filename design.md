Here is the **Final Updated Design Document (Version 1.2)**.

Since you just fixed the `claude` command, you are now ready to copy the **"One-Shot Prompt"** section (Section 4) and paste it directly into your terminal.

---

# Design Document: Costco Price Drop & "Golden Ticket" App

**Version:** 1.2 (Windows/Mock-Mode + User Flow)
**Date:** January 11, 2026
**Status:** Ready for One-Shot Generation

---

## 1. References & Resources

This section lists the exact open-source libraries and logic needed to build this system.

### **A. Core Logic & Prior Art**

* **Receipt Parsing:** Logic derived from [`costco-importer`](https://www.google.com/search?q=%5Bhttps://github.com/garyhtou/costco-importer%5D(https://github.com/garyhtou/costco-importer)) (Handling "Instant Savings" and "A/E" tax codes).
* **Price Scraping:** Logic derived from [`CostcoPriceTracker`](https://www.google.com/search?q=%5Bhttps://github.com/aransaseelan/CostcoPriceTracker%5D(https://github.com/aransaseelan/CostcoPriceTracker)).

### **B. AI & OCR Models**

* **Primary Model:** [`Donut` (Document Understanding Transformer)](https://www.google.com/search?q=%5Bhttps://github.com/clovaai/donut%5D(https://github.com/clovaai/donut)).
* **Dataset:** [`CORD` (Consolidated Receipt Dataset)](https://www.google.com/search?q=%5Bhttps://huggingface.co/datasets/naver-clova-ix/cord-v2%5D(https://huggingface.co/datasets/naver-clova-ix/cord-v2)).

### **C. Apple Wallet Integration**

* **Library:** [`py-pkpass`](https://www.google.com/search?q=%5Bhttps://github.com/GlitchOo/py-pkpass%5D(https://github.com/GlitchOo/py-pkpass)).

---

## 2. System Architecture (In-Store "Golden Ticket" Use Case)

### **The User Flow**

1. **Purchase:** User buys items at Costco.
2. **Scan:** User opens app and snaps a photo of the receipt immediately.
3. **Monitor:** App monitors those items for 30 days.
4. **Alert:** Price drop detected on "Dyson Vacuum" (-$50).
5. **Action:** User clicks notification. App generates a "Golden Ticket" (Apple Wallet Pass).
6. **Redemption:** User walks to Returns desk, shows the pass on their iPhone/Watch. Clerk scans barcode. Refund issued.

### **The Technical Stack**

* **Mobile App:** Flutter (Dart)
* **Backend API:** Python (FastAPI)
* **OCR Engine:** Donut (Hugging Face) — *Mocked for MVP*
* **Wallet Generator:** py-pkpass — *Mock Mode enabled*

---

## 3. Initial Prerequisites

1. **Windows Setup:** Ensure `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` has been run in PowerShell.
2. **Test Data:** Save a picture of a receipt as `test_receipt.jpg` in your project folder.
3. **Environment:** VS Code + Python 3.10+ installed.

---

## 4. The "One-Shot" Prompt

**Copy EVERYTHING below this line and paste it into Claude:**

---

**Role:** You are a Senior Full-Stack Architect and Python Engineer on a Windows environment.
**Goal:** Scaffolding a "Costco Price Drop & Refund" backend API.

**Context:**
We are building an app that scans Costco receipts, tracks prices, and generates Apple Wallet (.pkpass) "Golden Tickets" for refunds.

**Task:**
Generate the file structure and key code files for the **Backend API**.

**Please generate the following files:**

1. `main.py` - FastAPI entry point with routes `/upload-receipt` and `/generate-pass/{item_id}`.
2. `models.py` - Pydantic models for Receipt and Item schema.
3. `services/ocr.py` - Service that mocks the extraction of Item IDs and Prices using Regex (e.g., look for `123456 ItemName 19.99`).
4. `services/wallet.py` - Service to generate `.pkpass` files.
5. `requirements.txt` - `fastapi`, `uvicorn`, `python-multipart`, `py-pkpass`, `pillow`.
6. `README.md` - **CRITICAL:** Documentation on how to install, run, and test the app.

**Specific Logic to Implement (CRITICAL):**

* **In `services/wallet.py` (Mock Mode):** Check if `key.pem` and `pass.pem` exist.
* **IF NOT FOUND:** Do **NOT** crash. Print `"WARNING: Apple Certificates not found. MOCK PASS GENERATED."` and return a dummy success file.


* **In `README.md`:** Include a "Based User Flow" section describing the user journey. Include a "Testing Guide" with exact `curl` commands to upload `test_receipt.jpg` to the local server to verify it works.

**Output:**
Provide the code in a single artifact, organized by filename. Ensure all file paths use `os.path.join` for Windows compatibility.

---