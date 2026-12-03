import os
from dotenv import load_dotenv

load_dotenv()

# API SETTINGS
API_URL = os.getenv("PLANTING_API_URL")
API_TOKEN = os.getenv("API_TOKEN")

# DATABASE SETTINGS
DB_SERVER = os.getenv("DB_SERVER")
DB_NAME = os.getenv("DB_NAME")

DB_DRIVER = os.getenv(
    "DB_DRIVER",
    "ODBC Driver 18 for SQL Server"
)

DB_TRUST_CERTIFICATE = os.getenv(
    "DB_TRUST_CERTIFICATE",
    "yes"
)