
import sys
import os

# Add the project directory to sys.path
project_dir = r"c:\Users\sreej\.cursor\projects\CloudBasedSystemMonitoringDashboard"
sys.path.append(project_dir)

try:
    with open(os.path.join(project_dir, "models.py"), "r", encoding="utf-16") as f:
        print(f.read())
except Exception as e:
    # Try default encoding if utf-16 fails
    try:
        with open(os.path.join(project_dir, "models.py"), "r") as f:
            print(f.read())
    except Exception as e2:
        print(f"Error reading file: {e}, {e2}")
