import socket
import json
import time
import logging
import threading
import random


# ============================================================
# LOGGING SETUP
# ============================================================


class ColorFormatter(logging.Formatter):
    BOLD = "\033[1m"
    RESET = "\033[0m"

    COLORS = {
        "DEBUG": "\033[34m",
        "INFO": "\033[32m",
        "WARNING": "\033[33m",
        "ERROR": "\033[31m",
        "CRITICAL": "\033[31m",
    }

    def format(self, record):
        now = time.localtime()
        timestamp = f"{now.tm_min:02d}:{now.tm_sec:02d}"

        color = self.COLORS.get(record.levelname, "")
        levelname = f"{color}{self.BOLD}{record.levelname}{self.RESET}"
        threadname = f"{self.BOLD}{record.threadName}{self.RESET}"

        msg = super().format(record)
        return f"[{timestamp}] {levelname} from {threadname}: {msg}"


logger = logging.getLogger("FTCP")
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
handler.setFormatter(ColorFormatter("%(message)s"))
logger.addHandler(handler)


# ============================================================
# EHTTP RESPONSE
# ============================================================


def make_ehttp_response(cid: int, code: int, data=None):
    return json.dumps({"cid": cid, "code": int(code), "data": data}).encode("utf-8")


# ============================================================
# FTCP SERVER
# ============================================================


class FTCPServer:
    def __init__(self, host="0.0.0.0", port=3001, timeout=1.0):
        self.host = host
        self.port = port
        self.timeout = timeout

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind((host, port))
        self.sock.settimeout(0.1)  # fast polling

        self.routes = {}
        self.pending = {}  # cid -> threading.Event
        self.ack_received = {}  # cid -> bool
        self.lock = threading.Lock()

        logger.info(f"Server listening on {host}:{port}")

        # Start receiver loop
        threading.Thread(target=self._receiver_loop, daemon=True).start()

    def route(self, endpoint):
        def decorator(func):
            self.routes[endpoint] = func
            logger.info(f"Registered endpoint: {endpoint}")
            return func

        return decorator

    def listen(self):
        logger.info("FTCP main loop started")
        while True:
            time.sleep(1)

    # --------------------------------------------------------
    # Single recv loop for ALL packets
    # --------------------------------------------------------
    def _receiver_loop(self):
        while True:
            try:
                raw, addr = self.sock.recvfrom(65535)
            except socket.timeout:
                continue

            try:
                # Is it an ACK?
                text = raw.decode("utf-8")
                if text.startswith("ACK:"):
                    cid = int(text.split(":")[1])
                    with self.lock:
                        if cid in self.pending:
                            self.ack_received[cid] = True
                            self.pending[cid].set()
                    continue

                # Otherwise it's a request
                req = json.loads(text)
            except:
                logger.warning("Malformed packet")
                continue

            threading.Thread(
                target=self._handle_request, args=(req, addr), daemon=True
            ).start()

    # --------------------------------------------------------
    def _handle_request(self, req, addr):
        cid = req.get("cid")
        endpoint = req.get("endpoint")
        payload = req.get("data", {})

        if endpoint not in self.routes:
            resp = make_ehttp_response(cid, 404, {"error": "Unknown endpoint"})
        else:
            status, out = self.routes[endpoint](payload)
            resp = make_ehttp_response(cid, status, out)

        self._send_with_ack(cid, resp, addr)

    # --------------------------------------------------------
    # ACK-handled sending (no recvfrom here!)
    # --------------------------------------------------------
    def _send_with_ack(self, cid, resp, addr):
        event = threading.Event()

        with self.lock:
            self.pending[cid] = event
            self.ack_received[cid] = False

        for attempt in range(3):
            logger.debug(f"Sending to {addr} (cid={cid}, attempt={attempt + 1})")
            self.sock.sendto(resp, addr)

            if event.wait(self.timeout):
                break

        with self.lock:
            del self.pending[cid]
            ack = self.ack_received.pop(cid, False)

        if not ack:
            logger.warning(f"No ACK for cid={cid}")


# ============================================================
# FTCP CLIENT
# ============================================================


class FTCPClient:
    def __init__(self, timeout=1.0):
        self.timeout = timeout
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.settimeout(timeout)

    def request(self, url: str, data=None):
        host, port, endpoint = self._parse_url(url)
        cid = random.randint(1, 2**31 - 1)

        packet = json.dumps({"cid": cid, "endpoint": endpoint, "data": data}).encode()

        self.sock.sendto(packet, (host, port))

        try:
            raw, addr = self.sock.recvfrom(65535)
        except socket.timeout:
            return None, {"error": "No response"}

        try:
            decoded = json.loads(raw.decode())
            if decoded["cid"] != cid:
                return None, {"error": "CID mismatch"}
            code = decoded["code"]
            content = decoded["data"]
        except:
            return None, {"error": "Malformed response"}

        self.sock.sendto(f"ACK:{cid}".encode(), addr)

        return code, content

    def _parse_url(self, url: str):
        if "/" not in url:
            raise ValueError("URL must have endpoint")

        host_port, endpoint = url.split("/", 1)
        if ":" not in host_port:
            raise ValueError("URL must specify port")

        host, port_str = host_port.split(":")
        return host, int(port_str), "/" + endpoint
