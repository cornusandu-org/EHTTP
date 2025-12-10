from ehttp import FTCPClient

client = FTCPClient()

code, resp = client.request("127.0.0.1:3001/hello", {"name": "Alice"})
print(code, resp)

code, resp = client.request("127.0.0.1:3001/add", {"x": 10, "y": 20})
print(code, resp)

a = 0
for i in range(50):
    code, resp = client.request("127.0.0.1:3001/add", {"x": 10, "y": a})
    print(code, resp)
    a = resp['sum']
