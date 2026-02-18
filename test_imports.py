
import sys
import os

project_path = r"c:\Users\sreej\.cursor\projects\CloudBasedSystemMonitoringDashboard"
sys.path.insert(0, project_path)

try:
    print("Testing imports...")
    from flask import Flask, jsonify, request
    print("flask OK")
    from lib_config.config_loader import load_config
    print("lib_config OK")
    from lib_utils.logging_setup import setup_logging
    print("lib_utils OK")
    from lib_blocktimer import BlockTimer
    print("lib_blocktimer OK")
    from lib_metrics_datamodel.metrics_datamodel import Device, DataSnapshot
    print("lib_metrics_datamodel OK")
    from database import SessionLocal
    print("database OK")
    from models import People
    print("models OK")
    print("All imports successful!")
except Exception as e:
    print(f"Import failed: {e}")
    import traceback
    traceback.print_exc()
