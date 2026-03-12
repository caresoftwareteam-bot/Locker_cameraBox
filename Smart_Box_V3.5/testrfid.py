#!/usr/bin/env python3
import requests
import sys
import time
API_URL = "http://127.0.0.1:5000/scan"
TIMEOUT = 1

def main():
    try:
        resp = requests.post(API_URL)
    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {e}", file=sys.stderr)
        sys.exit(1)

    try:
        data = resp.json()
    except ValueError:
        print(f"❌ Response is not valid JSON: {resp.text}", file=sys.stderr)
        sys.exit(1)

    if resp.status_code == 200 and isinstance(data.get("tags"), list):
        print(data["tags"])

    else:
        print(data.get("error", f"Unknown response (status {resp.status_code})"))
while 1:
    main()
    time.sleep(0.2)
    print("====================================")
