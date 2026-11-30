# 🎙️ Dukaan-Mitra (दुकान मित्र)

> **Voice-First Smart Assistant & Multi-Shop Ledger for Small Retailers & Kirana Stores**  
> *Record sales, expenses, inventory, and udhaar just by speaking — in English, हिन्दी, or తెలుగు.*

---

## 🚀 Quick Start (One Command with Docker)

Dukaan-Mitra is fully containerized. Start the application with a single command:

```bash
docker compose up
```

Once started, open your browser and navigate to:
👉 **[http://localhost:8501](http://localhost:8501)**

---

## 🔑 Zero-Key & Zero-Configuration Guarantee

In compliance with the build requirements:
- **No Secret Keys Required**: Dukaan-Mitra starts and shows its main screen immediately without requiring any OpenAI, Google, or external cloud secret keys.
- **Built-in Offline Engine**: Voice parsing, multilingual natural language understanding (English, Hindi, Telugu), SQLite database, and business intelligence logic run locally and offline out-of-the-box.
- **Starts Without `.env`**: The application starts seamlessly without any `.env` file. An optional `.env.example` is provided for custom port or path configuration.
- **Key Status Feedback**: If an external cloud LLM feature is queried or checked, the app clearly displays a `Key not set` indicator while continuing normal operation using the local engine.

---

## 🏪 Demo Account (Pre-Seeded & Ready)

For instant evaluation, sample data is automatically pre-seeded on first run:

- **1-Click Demo Login**: Click the **"🚀 Quick Demo Login"** button on the welcome screen for instant access!
- **Or enter manually**:
  - **Username**: `demo`
  - **Password**: `demo123`
- **Pre-loaded Shops**:
  1. *Sri Lakshmi Kirana Store* (Small Kirana Shop with sample groceries, sales, and udhaar records)
  2. *FreshMart Supermarket* (Supermarket setup with categorized aisles, stock alerts, and customer tabs)

---

## 🌟 Key Features

1. **🎙️ Voice-First Interaction**
   - Natural spoken input in **English**, **हिन्दी (Hindi)**, and **తెలుగు (Telugu)**.
   - Speak commands like:
     - *"I sold rice for 500 rupees"* (Recorded directly into today's sales).
     - *"I spent 250 rupees on electricity"* (Logged under shop expenses).
     - *"Add 20 packets of biscuits to stock"* (Instantly updates inventory).
     - *"Ravi owes me 300 rupees"* (Recorded into Ravi's Udhaar credit ledger).
     - *"Who owes me money?"* (Instant breakdown of outstanding balances).
   - Text-to-speech audio response and browser transcription.

2. **🏬 True Multi-Shop Management**
   - Manage multiple shops under a single owner account.
   - Strict data isolation: each shop has its own unique Shop ID (e.g. `VL-XXXXXX`), products, inventory, customers, and reports.

3. **📒 Udhaar (Credit) Ledger**
   - Track customer credit and partial repayments with full audit history.
   - One-click customer ledger view with masking for privacy.

4. **📦 Smart Inventory & Low-Stock Alerts**
   - Real-time stock tracking with color-coded stock health indicators (🟢 In Stock, 🟠 Low Stock, 🔴 Out of Stock).
   - Instant restocking via voice or form.

5. **🛒 Customer Self-Service Mode & QR Deep Links**
   - Each shop has a downloadable QR code.
   - Customers can scan the QR code to open that shop directly on their phone, check real-time product prices, stock availability, shelf locations, and build a shopping list with estimated totals.

---

## ⚙️ Environment Variables (Optional)

Dukaan-Mitra runs without any environment variables. If you wish to customize ports or database locations, copy `.env.example`:

```bash
cp .env.example .env
```

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `VOICELEDGER_PUBLIC_URL` | `http://localhost:8501` | Base URL embedded in customer QR codes |
| `VOICELEDGER_DB` | `data/voiceledger.db` | Path to persistent SQLite database |
| `GEMINI_API_KEY` | *(None)* | Optional cloud LLM key (app runs 100% offline without it) |
| `OPENAI_API_KEY` | *(None)* | Optional cloud LLM key (app runs 100% offline without it) |

---

## 🐳 Docker Setup Details

- **Docker Compose File**: `docker-compose.yml`
- **Exposed Port**: `8501:8501`
- **Persistent Volume**: `./data:/app/data` (ensures your database persists across container restarts)
- **Base Image**: `python:3.11-slim` with system speech dependencies (`flac`, `tzdata`)

To rebuild and start fresh:
```bash
docker compose up --build
```

---

## 💻 Manual Setup (Without Docker)

If running directly in Python:

```bash
# 1. Create and activate virtual environment
python -m venv venv
# On Windows:
.\venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the application
streamlit run app.py
```

---

## 📂 Project Architecture

```
Dukaan-Mitra/
├── app.py                # Main Streamlit UI, multi-shop router & navigation (>1,000 lines)
├── assistant.py          # Multilingual NLU, rule matching, key status handling (~450 lines)
├── database.py           # SQLite schema, isolation, transactions, seed data (~740 lines)
├── voice.py              # Speech recognition & browser text-to-speech integration
├── requirements.txt      # Pinned Python dependencies
├── Dockerfile            # Container configuration with healthcheck
├── docker-compose.yml    # Single-command start definition
├── .env.example          # Sample environment configuration
└── data/                 # SQLite database storage directory
```

*Total code: >2,200 lines of original, purpose-built code.*
