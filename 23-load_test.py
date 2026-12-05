"""Tiny load test: N threads x M requests against /chat, prints throughput and latency percentiles.
Usage: python load_test.py http://localhost:8000 [threads] [requests_per_thread]
"""
import json
import sys
import threading
import time
import urllib.request

def main():
    base = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
    threads = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    per = int(sys.argv[3]) if len(sys.argv) > 3 else 50
    lat, errs, lock = [], [0], threading.Lock()


    def worker():
        sid = None
        for i in range(per):
            data = json.dumps({"message": f"hello {i}", "session_id": sid}).encode()
            req = urllib.request.Request(base + "/chat", data, {"Content-Type": "application/json"})
            t0 = time.perf_counter()
            try:
                sid = json.load(urllib.request.urlopen(req, timeout=10))["session_id"]
                ok = True
            except Exception:
                ok = False
            with lock:
                lat.append((time.perf_counter() - t0) * 1000)
                errs[0] += 0 if ok else 1


    t0 = time.perf_counter()
    ts = [threading.Thread(target=worker) for _ in range(threads)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    wall = time.perf_counter() - t0
    lat.sort()
    print(f"requests={len(lat)} errors={errs[0]} rps={len(lat) / wall:.1f} "
          f"p50={lat[len(lat) // 2]:.1f}ms p95={lat[int(len(lat) * .95)]:.1f}ms")


if __name__ == "__main__":
    main()
