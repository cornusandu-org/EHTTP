import time
import threading
import requests
from ehttp import FTCPServer, FTCPClient, logger

logger.setLevel('ERROR')

from http.server import BaseHTTPRequestHandler, HTTPServer


############################################################
# 1. SIMPLE HTTP SERVER
############################################################

class HTTPHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"msg":"ok"}')

    def log_message(self, format, *args):
        return  # silence logging


def start_http_server(port=8080):
    server = HTTPServer(("127.0.0.1", port), HTTPHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


############################################################
# 2. FTCP SERVER
############################################################

def start_ftcp_server(port=3001):
    server = FTCPServer(port=port)

    @server.route("/ping")
    def ping(data):
        return 200, {"msg": "ok"}

    t = threading.Thread(target=server.listen, daemon=True)
    t.start()
    return server


############################################################
# 3. BENCHMARK FUNCTIONS
############################################################

def benchmark_http(url, N=2000):
    start = time.perf_counter()
    for _ in range(N):
        resp = requests.get(url)
        _ = resp.text
    duration = time.perf_counter() - start
    return duration, N / duration


def benchmark_ftcp(url, N=2000):
    client = FTCPClient()
    lost = 0

    start = time.perf_counter()

    for _ in range(N):
        code, data = client.request(url)
        if code is None:
            lost += 1

    duration = time.perf_counter() - start
    return duration, N / duration, lost


############################################################
# 4. MULTI-RUN AVERAGE BENCHMARK
############################################################

def run_multiple_http(url, runs=20, N=2000):
    times = []
    rps_values = []

    for i in range(runs):
        duration, rps = benchmark_http(url, N)
        times.append(duration)
        rps_values.append(rps)
        print(f"  Run {i+1}: time={duration:.4f}s, RPS={rps:.2f}")

    avg_time = sum(times) / runs
    avg_rps = sum(rps_values) / runs

    return avg_time, avg_rps


def run_multiple_ftcp(url, runs=20, N=2000):
    times = []
    rps_values = []
    losses = []

    for i in range(runs):
        duration, rps, lost = benchmark_ftcp(url, N)
        times.append(duration)
        rps_values.append(rps)
        losses.append(lost)
        print(f"  Run {i+1}: time={duration:.4f}s, RPS={rps:.2f}, lost={lost}")

    avg_time = sum(times) / runs
    avg_rps = sum(rps_values) / runs
    avg_loss = sum(losses) / runs

    return avg_time, avg_rps, avg_loss


############################################################
# 5. MAIN EXECUTION
############################################################

if __name__ == "__main__":
    N = 2000
    RUNS = 20

    print("Starting servers...")
    http_server = start_http_server()
    ftcp_server = start_ftcp_server()

    time.sleep(0.3)

    print("\n=== Benchmarking HTTP over TCP ===")
    http_time, http_rps = run_multiple_http(
        "http://127.0.0.1:8080/",
        runs=RUNS,
        N=N
    )

    print("\n=== Benchmarking EHTTP over FTCP ===")
    ftcp_time, ftcp_rps, ftcp_loss = run_multiple_ftcp(
        "127.0.0.1:3001/ping",
        runs=RUNS,
        N=N
    )

    print("\n========== FINAL AVERAGE RESULTS ==========")
    print(f"HTTP avg time:      {http_time:.4f}s")
    print(f"HTTP avg RPS:       {http_rps:.2f}")
    print()
    print(f"EHTTP+FTCP avg time: {ftcp_time:.4f}s")
    print(f"EHTTP+FTCP avg RPS:  {ftcp_rps:.2f}")
    print(f"EHTTP+FTCP avg lost: {ftcp_loss:.2f} (per {N} requests)")
    print()
    print(f"Overall speedup:    {ftcp_rps / http_rps:.2f}× faster")
    print("===========================================")
