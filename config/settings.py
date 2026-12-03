import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# =================================
# API SETTINGS
# =================================

API_URL = os.getenv("PLANTING_API_URL")
API_TOKEN = os.getenv("API_TOKEN")

# =================================
# DATABASE SETTINGS
# =================================

DB_SERVER = os.getenv("DB_SERVER", "localhost")
DB_NAME = os.getenv("DB_NAME", "fdim")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")

DB_DRIVER = os.getenv(
    "DB_DRIVER",
    "ODBC Driver 18 for SQL Server"
)

DB_TRUST_CERTIFICATE = os.getenv(
    "DB_TRUST_CERTIFICATE", "yes"
)

# =================================
# VALIDATION
# =================================

if not DB_SERVER:
    raise ValueError("DB_SERVER is missing")

if not DB_NAME:
    raise ValueError("DB_NAME is missing")