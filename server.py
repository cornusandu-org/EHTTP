from ehttp import FTCPServer

server = FTCPServer(port=3001)

@server.route("/hello")
def hello(data):
    name = data.get("name", "world")
    return 200, {"msg": f"Hello {name}"}

@server.route("/add")
def add(data):
    x = data.get("x", 0)
    y = data.get("y", 0)
    return 200, {"sum": x + y}

server.listen()
