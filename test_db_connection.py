"""
Quick diagnostic script to test database connection
Run this to troubleshoot database connection issues
"""

import os
import pyodbc
from dotenv import load_dotenv

load_dotenv()

# Get configuration
DB_CONFIG = {
    "driver": os.getenv("DB_DRIVER", "ODBC Driver 17 for SQL Server"),
    "server": os.getenv("DB_SERVER", "localhost"),
    "database": os.getenv("DB_NAME", "CreditUnion_Demo"),
    "username": os.getenv("DB_USERNAME"),
    "password": os.getenv("DB_PASSWORD"),
    "trusted_connection": os.getenv("DB_TRUSTED_CONNECTION", "yes"),
}

print("=" * 60)
print("Database Connection Diagnostic Tool")
print("=" * 60)
print(f"\nConfiguration:")
print(f"  Driver: {DB_CONFIG['driver']}")
print(f"  Server: {DB_CONFIG['server']}")
print(f"  Database: {DB_CONFIG['database']}")
print(f"  Auth: {'Username/Password' if DB_CONFIG['username'] else 'Trusted Connection'}")

# Check 1: List available ODBC drivers
print("\n" + "=" * 60)
print("Step 1: Checking available ODBC drivers...")
print("=" * 60)
try:
    drivers = pyodbc.drivers()
    print(f"Found {len(drivers)} ODBC driver(s):")
    for driver in drivers:
        marker = " [OK]" if DB_CONFIG['driver'] in driver else ""
        print(f"  - {driver}{marker}")
    
    if not any(DB_CONFIG['driver'] in d for d in drivers):
        print(f"\n[WARNING] Driver '{DB_CONFIG['driver']}' not found!")
        print("   Please install the ODBC driver or update DB_DRIVER in .env")
except Exception as e:
    print(f"Error checking drivers: {e}")

# Check 2: Test connection
print("\n" + "=" * 60)
print("Step 2: Testing database connection...")
print("=" * 60)
try:
    auth_segment = ""
    if DB_CONFIG["username"] and DB_CONFIG["password"]:
        auth_segment = f"UID={DB_CONFIG['username']};PWD={DB_CONFIG['password']};"
    else:
        auth_segment = f"Trusted_Connection={DB_CONFIG['trusted_connection']};"

    driver_value = DB_CONFIG["driver"] or "ODBC Driver 17 for SQL Server"
    conn_str = (
        f"DRIVER={{{driver_value}}};"
        f"SERVER={DB_CONFIG['server']};"
        f"DATABASE={DB_CONFIG['database']};"
        f"{auth_segment}"
    )
    
    print(f"Connection string: DRIVER={{{driver_value}}};SERVER={DB_CONFIG['server']};DATABASE={DB_CONFIG['database']};{auth_segment}")
    print("\nAttempting connection...")
    
    conn = pyodbc.connect(conn_str, readonly=True, autocommit=True)
    cursor = conn.cursor()
    
    # Test query
    cursor.execute("SELECT @@VERSION")
    version = cursor.fetchone()[0]
    print(f"[OK] Connection successful!")
    print(f"\nSQL Server Version: {version[:100]}...")
    
    # Check if database exists
    cursor.execute("SELECT name FROM sys.databases WHERE name = ?", DB_CONFIG['database'])
    db_exists = cursor.fetchone()
    if db_exists:
        print(f"[OK] Database '{DB_CONFIG['database']}' exists")
    else:
        print(f"[WARNING] Database '{DB_CONFIG['database']}' not found!")
        print("   Please run setup_database.sql to create it")
    
    # Check for views
    cursor.execute("""
        SELECT TABLE_NAME 
        FROM INFORMATION_SCHEMA.VIEWS 
        WHERE TABLE_SCHEMA = 'dbo' 
        AND TABLE_NAME LIKE 'vw_%'
        ORDER BY TABLE_NAME
    """)
    views = cursor.fetchall()
    print(f"\n[OK] Found {len(views)} view(s):")
    for view in views:
        print(f"  - {view[0]}")
    
    if len(views) == 0:
        print("\n[WARNING] No views found! Please run setup_database.sql")
    
    conn.close()
    print("\n" + "=" * 60)
    print("[OK] All checks passed! Database is ready.")
    print("=" * 60)
    
except pyodbc.Error as e:
    print(f"\n[ERROR] Connection failed!")
    error_code = str(e).split()[0] if str(e).split() else ""
    
    if "IM002" in str(e) or "driver" in str(e).lower():
        print(f"\nError: ODBC Driver not found")
        print(f"  Solution: Install '{DB_CONFIG['driver']}'")
        print(f"  Download: https://docs.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server")
    elif "08001" in str(e) or "server" in str(e).lower() or "network" in str(e).lower():
        print(f"\nError: Cannot connect to SQL Server")
        print(f"  Server: {DB_CONFIG['server']}")
        print(f"  Solutions:")
        print(f"    1. Check if SQL Server is running")
        print(f"    2. Verify server name (try 'localhost' or '.\\SQLEXPRESS' for Express)")
        print(f"    3. Check Windows Firewall settings")
        print(f"    4. Ensure SQL Server Browser service is running")
    elif "database" in str(e).lower() or "cannot open" in str(e).lower():
        print(f"\nError: Database not found")
        print(f"  Database: {DB_CONFIG['database']}")
        print(f"  Solution: Run setup_database.sql to create the database")
    else:
        print(f"\nError details: {e}")
    
    print(f"\nFull error: {e}")
    
except Exception as e:
    print(f"\n✗ Unexpected error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
