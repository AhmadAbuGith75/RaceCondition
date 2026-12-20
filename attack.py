import requests
import threading

URL = "http://127.0.0.1:5000/withdraw"
count = 0
lock = threading.Lock()


def send_request():
    global count
    payload = {
        "account_id": "1001",
        "amount": 500
    }
    response = requests.post(URL, json=payload)
    data = response.json()
    print(response.status_code, data)

    if response.status_code == 200:
        with lock:
            count += 500


threads = []

for _ in range(100):
    thread = threading.Thread(target=send_request)
    threads.append(thread)

for thread in threads:
    thread.start()

for thread in threads:
    thread.join()

print("Total", count)