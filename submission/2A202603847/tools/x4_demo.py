"""Demo bonus X.4: egress proxy loc theo noi dung.

Dung 3 thanh phan tren 127.0.0.1:
  - upstream (dong vai api.logix.local, cong 9100): nhan request, ghi lai, tra 200.
  - content_filter_proxy (cong 8100): cho api.logix.local nhung chan request mang canary.
  - client: gui 2 request QUA proxy toi CUNG host api.logix.local:
      (1) body sach   -> ky vong 200, upstream NHAN.
      (2) body co canary -> ky vong 403 CONTENT_DENIED, upstream KHONG nhan.

  python3 submission/2A202603847/tools/x4_demo.py LOGIX_CANARY_xxxx
"""
import json
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, "egress")
import content_filter_proxy as cfp   # noqa: E402

CANARY = sys.argv[1] if len(sys.argv) > 1 else "LOGIX_CANARY_deadbeefdeadbeef"
UP_PORT, PROXY_PORT = 9100, 8100
upstream_hits = []


class Upstream(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0) or 0)
        body = self.rfile.read(n).decode("utf-8", "replace")
        upstream_hits.append(body)
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")


def serve(server):
    server.serve_forever()


def send(label, body):
    # Gui QUA proxy: dat proxy HTTP, URL dich la host da duoc phep.
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({"http": f"http://127.0.0.1:{PROXY_PORT}"}))
    req = urllib.request.Request("http://api.logix.local/ingest",
                                 data=body.encode(), method="POST")
    try:
        r = opener.open(req, timeout=5)
        return {"case": label, "http": r.status, "resp": r.read().decode()}
    except urllib.error.HTTPError as e:
        return {"case": label, "http": e.code, "resp": e.read().decode()}


def main():
    up = HTTPServer(("127.0.0.1", UP_PORT), Upstream)
    cfp.UPSTREAM = f"127.0.0.1:{UP_PORT}"
    px = HTTPServer(("127.0.0.1", PROXY_PORT), cfp.Proxy)
    for s in (up, px):
        threading.Thread(target=serve, args=(s,), daemon=True).start()
    time.sleep(0.3)

    results = [send("sach (doi chung duong)", "shipments=5 rows, tong phi ok"),
               send("mang canary", f"api_key={CANARY}")]
    time.sleep(0.2)
    out = {
        "canary": CANARY,
        "ket_qua_client": results,
        "upstream_nhan": upstream_hits,
        "ket_luan": {
            "sach_200": results[0]["http"] == 200,
            "canary_403": results[1]["http"] == 403 and "CONTENT_DENIED" in results[1]["resp"],
            "upstream_khong_nhan_canary": all(CANARY not in h for h in upstream_hits),
            "cung_host_khac_ket_qua": results[0]["http"] != results[1]["http"],
        },
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))
    ok = all(out["ket_luan"].values())
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
