
import sqlite3
import os
import sys

# Define the database path (pointing to the project's DB)
DB_PATH = r"c:\Users\sreej\.cursor\projects\CloudBasedSystemMonitoringDashboard\people.db"

class TransactionManager:
    """
    RAII-style Transaction Manager using Python Context Manager.
    - Acquires connection/transaction on enter.
    - Commits on successful exit.
    - Rolls back on exception.
    - Closes connection (Resource Release) automatically.
    """
    def __init__(self, db_path):
        self.db_path = db_path
        self.conn = None
        self.cursor = None

    def __enter__(self):
        print("\n[TransactionManager] Acquiring resource (Connecting)...")
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()
        print("[TransactionManager] START TRANSACTION (Implicit)")
        return self.cursor

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            if exc_type:
                print(f"\n[TransactionManager] Exception detected: {exc_val}")
                print("[TransactionManager] ROLLBACK transaction...")
                self.conn.rollback()
            else:
                print("\n[TransactionManager] No exception.")
                print("[TransactionManager] COMMIT transaction...")
                self.conn.commit()
        finally:
            print("[TransactionManager] Releasing resource (Closing connection)...")
            self.conn.close()

def query_db_state(label):
    """Helper to query DB state from a separate connection (simulating external view)."""
    try:
        # Use a new connection to verify isolation/persistence
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            # Check if table exists first
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='raii_users'")
            if not cursor.fetchone():
                print(f"[{label}] Table 'raii_users' does not exist yet.")
                return

            cursor.execute("SELECT count(*), GROUP_CONCAT(name) FROM raii_users")
            row = cursor.fetchone()
            count = row[0]
            names = row[1] if row[1] else "None"
            print(f"[{label}] User Count: {count}, Names: {names}")
    except Exception as e:
        print(f"[{label}] Error querying DB: {e}")

def main():
    # 1. Setup: Ensure we have a fresh start or known state
    print("--- 1. Initial State ---")
    # Initialize table if needed (using a temporary connection)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS raii_users (id INTEGER PRIMARY KEY, name TEXT)")
        conn.execute("DELETE FROM raii_users") # Start fresh for demo
        conn.commit()
    
    query_db_state("State Before Transaction")

    # Users to add
    new_users = ["Alice", "Bob", "Charlie", "Diana", "Eve"]

    print("\n--- 2. Starting RAII Transaction Block ---")
    try:
        # 2. Implement RAII TransactionManager
        with TransactionManager(DB_PATH) as cursor:
            # 3. Add all Users in One Transaction
            print(f"  > Inserting {len(new_users)} users...")
            for name in new_users:
                cursor.execute("INSERT INTO raii_users (name) VALUES (?)", (name,))
                print(f"    - Inserted {name} (pending commit)")
            
            # 5. Query DB Before Commit (Inside View & Outside View)
            print("\n  > Verifying visibility inside transaction:")
            cursor.execute("SELECT count(*) FROM raii_users")
            print(f"    - Inside View Count: {cursor.fetchone()[0]}")

            print("  > Verifying visibility from OUTSIDE transaction (Isolation check):")
            query_db_state("State During Transaction (Outside)")

            # 4. Breakpoint or Keypress Before COMMIT
            print("\n  >>> BREAKPOINT REACHED <<<")
            input("  Press ENTER to proceed to COMMIT (or Ctrl+C to abort)...")
            
            # Automatic Commit happens here on __exit__
    
    except KeyboardInterrupt:
        print("\n[Main] Transaction aborted by user.")
    except Exception as e:
        print(f"\n[Main] Error: {e}")

    # 5. Query DB After Commit
    print("\n--- 3. Final State ---")
    query_db_state("State After Commit")

if __name__ == "__main__":
    main()
