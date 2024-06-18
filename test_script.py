import requests
data = ['this is cool', 'this is very bad']

url = "http://localhost:3080/predict"

payload = {
    "data": data
}

response = requests.post(url, json=payload)

if response.status_code == 200:
    print("Request was successful.")
    print(response.json())
else:
    raise RuntimeError(f"Request failed with status code: {response.status_code} and Response: {response.text}")