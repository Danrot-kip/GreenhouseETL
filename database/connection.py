
import pyodbc

from config.settings import (
    DB_SERVER,
    DB_NAME,
    DB_DRIVER,
    DB_TRUST_CERTIFICATE
)


def get_connection():
    """
    Connect to SQL Server using Windows Domain Authentication.
    """

    connection_string = (
        f"DRIVER={{{DB_DRIVER}}};"
        f"SERVER={DB_SERVER};"
        f"DATABASE={DB_NAME};"
        "Trusted_Connection=yes;"
        f"TrustServerCertificate={DB_TRUST_CERTIFICATE};"
    )

    try:
        connection = pyodbc.connect(
            connection_string,
            timeout=30
        )

        return connection

    except pyodbc.Error as error:
        print(f"Database connection failed: {error}")
        raise


def test_connection():

    connection = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                @@SERVERNAME AS ServerName,
                DB_NAME() AS DatabaseName,
                SYSTEM_USER AS LoginUser,
                GETDATE() AS ConnectionTime
        """)

        result = cursor.fetchone()

        print("\nSQL SERVER CONNECTION SUCCESSFUL")
        print("--------------------------------")
        print(f"Server: {result.ServerName}")
        print(f"Database: {result.DatabaseName}")
        print(f"Login: {result.LoginUser}")
        print(f"Connected at: {result.ConnectionTime}")

        cursor.close()

    except Exception as error:
        print(f"Connection test failed: {error}")
        raise

    finally:
        if connection:
            connection.close()


if __name__ == "__main__":
    test_connection()
