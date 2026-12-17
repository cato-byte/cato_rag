"""Check a running service from start to end, with the real models.

Usage: python tests/check_service.py http://localhost:8080 ADMINISTRATOR_KEY
"""

import sys
import time

import httpx

address, key = sys.argv[1:]
client = httpx.Client(
    base_url=f"{address}/api", headers={"Authorization": f"Bearer {key}"}, timeout=300
)

DOCUMENTS = {
    "bakery.txt": "The bakery opens at seven in the morning. Bread is baked twice a day.",
    "invoice.txt": "Invoice 2041 must be paid before 31 March. The amount is 480 euros.",
    "sky.txt": "Saturn has seven main rings, made of ice and rock.",
}


def wait_until(ready, seconds=180):
    for _ in range(seconds):
        try:
            if ready():
                return
        except httpx.TransportError:
            pass  # the service is starting
        time.sleep(1)
    sys.exit("The service took too long.")


wait_until(lambda: client.get("/health").status_code == 200)
assert "<title>Cato RAG</title>" in httpx.get(address).text
assert httpx.get(f"{address}/api/collections").status_code == 401
print("Started: OK")

path = "/collections/check/documents"
for name, text in DOCUMENTS.items():
    client.put(f"{path}/{name}", content=text).raise_for_status()
wait_until(lambda: all(item["status"] == "ready" for item in client.get(path).json()))
print("Documents: OK")

question = {"question": "Quand faut-il payer la facture ?", "limit": 3}
found = client.post("/collections/check/search", json=question).raise_for_status().json()
assert found[0]["document"] == "invoice.txt", found
print("Search from French to English: OK")

if client.get("/me").json()["can_ask"]:
    reply = client.post("/collections/check/ask", json=question).raise_for_status().json()
    print(f"Answer: {reply}")
    assert "31" in reply["answer"]
    assert "invoice.txt" in [source["document"] for source in reply["sources"]]

for name in DOCUMENTS:
    client.delete(f"{path}/{name}").raise_for_status()
