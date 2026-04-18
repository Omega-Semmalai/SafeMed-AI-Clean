import requests
import os

API_KEY = os.getenv("XAI_API_KEY")

res = requests.post(
    "https://api.x.ai/v1/chat/completions",
    headers={"Authorization": f"Bearer {API_KEY}"},
    json={
        "model": "grok-beta",
        "messages": [{"role": "user", "content": "Hello"}]
    }
)

print(res.status_code)
print(res.text)