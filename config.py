import os
from dotenv import load_dotenv
load_dotenv()

ALPHA_VANTAGE_KEY = os.environ.get("ALPHA_VANTAGE_API_KEY", "")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USER = os.environ.get("SMTP_USER", "lifeislovesam@gmail.com")
SMTP_PASS = os.environ.get("SMTP_PASS", "")
EMAIL_TO = os.environ.get("EMAIL_TO", "iamsamios@icloud.com")

WATCHLIST = [
    {"symbol": "RELIANCE.BSE",  "name": "Reliance Industries", "sector": "Energy"},
    {"symbol": "TCS.BSE",       "name": "TCS",                  "sector": "IT"},
    {"symbol": "HDFCBANK.BSE",  "name": "HDFC Bank",            "sector": "Banking"},
    {"symbol": "INFY.BSE",      "name": "Infosys",              "sector": "IT"},
    {"symbol": "ICICIBANK.BSE", "name": "ICICI Bank",           "sector": "Banking"},
    {"symbol": "WIPRO.BSE",     "name": "Wipro",                "sector": "IT"},
    {"symbol": "AXISBANK.BSE",  "name": "Axis Bank",            "sector": "Banking"},
    {"symbol": "BAJFINANCE.BSE","name": "Bajaj Finance",        "sector": "NBFC"},
    {"symbol": "TATAMOTORS.BSE","name": "Tata Motors",          "sector": "Auto"},
    {"symbol": "ADANIENT.BSE",  "name": "Adani Enterprises",    "sector": "Conglomerate"},
    {"symbol": "MARUTI.BSE",    "name": "Maruti Suzuki",        "sector": "Auto"},
    {"symbol": "SUNPHARMA.BSE", "name": "Sun Pharma",           "sector": "Pharma"},
]
