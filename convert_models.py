
import os

path = r"c:\Users\sreej\.cursor\projects\CloudBasedSystemMonitoringDashboard\models.py"
with open(path, "rb") as f:
    content = f.read()

try:
    # Try to decode as UTF-16LE
    decoded = content.decode("utf-16le")
    print("Decoded successfully as UTF-16LE")
    with open(path, "w", encoding="utf-8") as f:
        f.write(decoded)
    print("Converted to UTF-8")
except Exception as e:
    print(f"Failed to decode: {e}")
