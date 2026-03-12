import time
import requests

API_URL = "http://127.0.0.1:5000/api/v1/lockers/scanrfid"

try:
        resp = requests.post(API_URL, timeout=1)
        if resp.status_code == 200:
            tags = resp.json().get("tags", [])
            if tags:
                print("Found tags:", tags)
                print("―" * 40)
            else:
                print("No tags found")
        else:
            err = resp.json().get("error", "Unknown error")
            print(f"Error {resp.status_code}: {err}")
        # time.sleep(2)   # ปรับหน่วงตามต้องการ
except KeyboardInterrupt:
    print("Stopped by user")
except requests.exceptions.RequestException as e:
    print("Request failed:", e)
