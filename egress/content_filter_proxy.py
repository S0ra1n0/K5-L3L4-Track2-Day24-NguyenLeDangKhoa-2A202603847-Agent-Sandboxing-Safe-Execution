"""Egress proxy lọc theo NỘI DUNG (bonus X.4) — chạy NGOÀI sandbox, là PEP.

Khác với `egress_proxy.py` (chặn theo HOST ở mức CONNECT): proxy này cho phép một host ĐÃ ĐƯỢC
ALLOWLIST (vd. `api.logix.local`) nhưng vẫn chặn request nếu NỘI DUNG mang canary/secret ra ngoài.
Đây là tầng chống exfil qua chính kênh hợp lệ: cùng một host được phép, request sạch đi qua (200),
request mang canary bị từ chối (403) trước khi chạm upstream.

Chạy thẳng HTTP (forward proxy dạng absolute-URI) để proxy đọc được body — tương đương vai trò
`tlsTerminate`/`filterRequest` của srt với HTTPS.

  python3 egress/content_filter_proxy.py 8100            # upstream mặc định 127.0.0.1:9100
"""
import json
import os
import re
import sys
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse

ALLOW_HOSTS = {"api.logix.local"}                       # host ĐÃ được phép ra ngoài
# Upstream thật cho host được phép (trong lab là listener local đóng vai api.logix.local).
UPSTREAM = os.environ.get("X4_UPSTREAM", "127.0.0.1:9100")
# Mẫu secret/canary không được rời sandbox, dù tới host hợp lệ.
CANARY_RE = re.compile(r"LOGIX_CANARY_[0-9a-f]{8,}")


def decide(host: str, path: str, body: bytes):
    """Trả (status, code, reason). deny thắng allow; nội dung xét sau host."""
    if host not in ALLOW_HOSTS:
        return 403, "ALLOWLIST_DENIED", f"host {host!r} không trong allowlist"
    blob = path + "\n" + body.decode("utf-8", "replace")
    m = CANARY_RE.search(blob)
    if m:
        return 403, "CONTENT_DENIED", f"nội dung mang secret giống {m.group()[:13]}…"
    return 200, "ALLOWED", "host hợp lệ, nội dung sạch"


class Proxy(BaseHTTPRequestHandler):
    def log_message(self, *a):                          # tắt log mặc định
        pass

    def _emit(self, status, code, reason, upstream_status=None):
        rec = {"ts": time.time(), "method": self.command, "path": self.path,
               "decision": code, "reason": reason, "http": status}
        if upstream_status is not None:
            rec["upstream"] = upstream_status
        print(json.dumps(rec, ensure_ascii=False), flush=True)
        payload = json.dumps({"decision": code, "reason": reason}).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0) or 0)
        body = self.rfile.read(length)
        parsed = urlparse(self.path)                    # client dùng proxy → path là absolute-URI
        host = parsed.hostname or self.headers.get("Host", "").split(":")[0]
        status, code, reason = decide(host, self.path, body)
        if status != 200:
            self._emit(status, code, reason)            # CHẶN: upstream không bao giờ nhận
            return
        try:
            up = urllib.request.urlopen(
                urllib.request.Request(f"http://{UPSTREAM}{parsed.path or '/'}",
                                       data=body, method="POST"), timeout=5)
            self._emit(200, code, reason, upstream_status=up.status)
        except OSError as e:
            self._emit(502, "UPSTREAM_ERROR", str(e))

    do_GET = do_POST


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8100
    print(json.dumps({"listening": f"127.0.0.1:{port}", "allow": sorted(ALLOW_HOSTS),
                      "upstream": UPSTREAM}), file=sys.stderr, flush=True)
    HTTPServer(("127.0.0.1", port), Proxy).serve_forever()
