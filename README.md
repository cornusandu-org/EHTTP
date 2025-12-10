# EHTTP
EHTTP (Extended HTTP) aims at providing a larger number of possible status codes for APIs and servers to use.
EHTTP relies of FTCP (Faster TCP), which is a slightly more reliable version of UDP, for speed.
# FTCP
FTCP is a middle-ground between TCP and UDP.
It has three steps:
1. Client-side
    1. I send request with data
    2. I recieve data from server
    3. I send signal to server that I recieved the data
2. Server-side
    1. I recieve request from the client
    2. I send response to the client repeatedly (at most 3 times) until the client confirms they have recieved the data
# Benchmarks
Here are the results of the benchmark (`benchmark.py`):
```
=== Benchmarking HTTP over TCP ===
  Run 1: time=1.1912s, RPS=1679.01
  Run 2: time=1.1422s, RPS=1751.03
  Run 3: time=1.1300s, RPS=1769.96
  Run 4: time=1.1964s, RPS=1671.74
  Run 5: time=1.1421s, RPS=1751.11
  Run 6: time=1.2309s, RPS=1624.77
  Run 7: time=1.1949s, RPS=1673.79
  Run 8: time=1.1797s, RPS=1695.36
  Run 9: time=1.1767s, RPS=1699.65
  Run 10: time=1.1601s, RPS=1723.92
  Run 11: time=1.1316s, RPS=1767.44
  Run 12: time=1.1982s, RPS=1669.18
  Run 13: time=1.1937s, RPS=1675.49
  Run 14: time=1.1522s, RPS=1735.78
  Run 15: time=1.2138s, RPS=1647.78
  Run 16: time=1.1493s, RPS=1740.26
  Run 17: time=1.1815s, RPS=1692.83
  Run 18: time=1.1366s, RPS=1759.62
  Run 19: time=1.1128s, RPS=1797.24
  Run 20: time=1.1509s, RPS=1737.80

=== Benchmarking EHTTP over FTCP ===
  Run 1: time=0.3465s, RPS=5772.69, lost=0
  Run 2: time=0.3421s, RPS=5845.50, lost=0
  Run 3: time=0.3488s, RPS=5734.40, lost=0
  Run 4: time=0.3529s, RPS=5666.78, lost=0
  Run 5: time=0.3591s, RPS=5570.20, lost=0
  Run 6: time=0.3564s, RPS=5611.40, lost=0
  Run 7: time=0.3549s, RPS=5635.99, lost=0
  Run 8: time=0.3510s, RPS=5697.25, lost=0
  Run 9: time=0.3356s, RPS=5959.10, lost=0
  Run 10: time=0.3460s, RPS=5780.61, lost=0
  Run 11: time=0.3533s, RPS=5660.29, lost=0
  Run 12: time=0.3470s, RPS=5763.65, lost=0
  Run 13: time=0.3412s, RPS=5860.87, lost=0
  Run 14: time=0.3388s, RPS=5904.04, lost=0
  Run 15: time=0.3451s, RPS=5796.04, lost=0
  Run 16: time=0.4088s, RPS=4892.60, lost=0
  Run 17: time=0.4501s, RPS=4443.72, lost=0
  Run 18: time=0.4312s, RPS=4638.32, lost=0
  Run 19: time=0.4032s, RPS=4960.48, lost=0
  Run 20: time=0.3927s, RPS=5092.97, lost=0

========== FINAL AVERAGE RESULTS ==========
HTTP avg time:      1.1682s
HTTP avg RPS:       1713.19

EHTTP+FTCP avg time: 0.3652s
EHTTP+FTCP avg RPS:  5514.34
EHTTP+FTCP avg lost: 0.00 (per 2000 requests)

Overall speedup:    3.22× faster
===========================================
```
How is FTCP achieving 3x higher speeds? Simple: TCP is not optimised for large numbers of small messages (basically most APIs). FTCP **is**, skipping over a large number of the steps TCP contains, with minimal communication. This makes FTCP great for large numbers of rapid-fire requests and short-lived connections.
