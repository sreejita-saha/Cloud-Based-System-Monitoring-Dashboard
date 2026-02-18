import requests
import time
import json
import sys
import subprocess
import os
import signal
# Configuration
BASE_URL = "http://127.0.0.1:8080"
PYTHON_CMD = ["py", "-3.14"]
APP_PATH = r"c:\Users\sreej\.cursor\projects\CloudBasedSystemMonitoringDashboard\app.py"
def start_server():
    print(f"Starting server: {' '.join(PYTHON_CMD)} {APP_PATH}")
    # Start process non-blocking
    proc = subprocess.Popen(
        PYTHON_CMD + [APP_PATH],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=os.path.dirname(APP_PATH)
    )
    return proc
def wait_for_server(retries=10, delay=1):
    for i in range(retries):
        try:
            requests.get(f"{BASE_URL}/hello")
            print("Server is up!")
            return True
        except requests.exceptions.ConnectionError:
            print(f"Waiting for server... ({i+1}/{retries})")
            time.sleep(delay)
    return False
def run_tests():
    # 1. Test POST /api/snapshot
    print("\n[TEST] POST /api/snapshot (Full payload)")
    payload = {
        "device": {"name": "test-device-01"},
        "timestamp": "2024-01-01T12:00:00Z",
        "metrics": [
            {"name": "cpu_usage", "value": 45.5},
            {"name": "ram_usage", "value": 60.2}
        ]
    }
    resp = requests.post(f"{BASE_URL}/api/snapshot", json=payload)
    print(f"Status: {resp.status_code}")
    if resp.status_code != 201:
        print(f"Response: {resp.text}")
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "success"
    print("  -> Success")
    
    # 2. Test POST /api/snapshot (Use Defaults)
    print("\n[TEST] POST /api/snapshot (Minimal payload)")
    payload2 = {
        "device": {"name": "test-device-01"},
        "metrics": [
            {"name": "cpu_usage", "value": 50.0}
        ]
    }
    resp = requests.post(f"{BASE_URL}/api/snapshot", json=payload2)
    print(f"Status: {resp.status_code}")
    assert resp.status_code == 201
    print("  -> Success")
    # 3. Test GET /api/snapshots
    print("\n[TEST] GET /api/snapshots?device_name=test-device-01")
    resp = requests.get(f"{BASE_URL}/api/snapshots?device_name=test-device-01")
    print(f"Status: {resp.status_code}")
    assert resp.status_code == 200
    data = resp.json()
    count = len(data['data'])
    print(f"Snapshots found: {count}")
    assert count >= 2
    assert data['data'][0]['device'] == "test-device-01"
    print("  -> Success")
    # 4. Test GET /api/devices
    print("\n[TEST] GET /api/devices")
    resp = requests.get(f"{BASE_URL}/api/devices")
    print(f"Status: {resp.status_code}")
    assert resp.status_code == 200
    data = resp.json()
    found = False
    for d in data['data']:
        if d['name'] == "test-device-01":
            found = True
            print(f"Found device: {d}")
            break
    assert found
    print("  -> Success")
    print("\n[SUMMARY] ALL TESTS PASSED!")
def main():
    proc = start_server()
    try:
        if wait_for_server():
            run_tests()
        else:
            print("Server failed to start in time.")
            outs, errs = proc.communicate(timeout=2)
            print("STDOUT:", outs.decode())
            print("STDERR:", errs.decode())
    except Exception as e:
        print(f"Test failed with error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("Stopping server...")
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
if __name__ == "__main__":
    main()
