"""Run Python on a PYNQ board through its Jupyter server, and copy files to
and from the board, with the REST API and a kernel websocket.

    set PYNQ_URL=http://<board>:9090 and PYNQ_PASSWORD
    python fpga/pynq_remote.py put <local> <remote>     (remote: relative to
    python fpga/pynq_remote.py get <remote> <local>      the Jupyter root)
    python fpga/pynq_remote.py run <script.py> [cwd]
"""

from __future__ import annotations

import base64
import datetime
import json
import os
import sys
import uuid

import requests
import websocket


class Board:
    def __init__(self, url=None, password=None):
        self.url = (url or os.environ["PYNQ_URL"]).rstrip("/")
        self.s = requests.Session()
        self.s.get(self.url + "/login", timeout=30)
        r = self.s.post(self.url + "/login", timeout=30, allow_redirects=False,
                        data={"password": password or os.environ["PYNQ_PASSWORD"],
                              "_xsrf": self.s.cookies.get("_xsrf", "")})
        self.h = {"X-XSRFToken": self.s.cookies.get("_xsrf", "")}
        r = self.s.get(self.url + "/api/status", timeout=30)
        if r.status_code != 200:
            raise RuntimeError(f"login failed ({r.status_code})")

    def put(self, local, remote):
        with open(local, "rb") as fh:
            data = base64.b64encode(fh.read()).decode()
        r = self.s.put(f"{self.url}/api/contents/{remote}", headers=self.h,
                       json={"type": "file", "format": "base64",
                             "content": data}, timeout=600)
        r.raise_for_status()

    def mkdir(self, remote):
        r = self.s.put(f"{self.url}/api/contents/{remote}", headers=self.h,
                       json={"type": "directory"}, timeout=60)
        r.raise_for_status()

    def get(self, remote, local):
        r = self.s.get(f"{self.url}/api/contents/{remote}", headers=self.h,
                       params={"type": "file", "format": "base64",
                               "content": 1}, timeout=600)
        r.raise_for_status()
        with open(local, "wb") as fh:
            fh.write(base64.b64decode(r.json()["content"]))

    def run(self, code, timeout=7200, echo=True):
        """Execute code in a fresh kernel; return (stdout text, ok)."""
        k = self.s.post(f"{self.url}/api/kernels", headers=self.h,
                        json={"name": "python3"}, timeout=60).json()
        sid = uuid.uuid4().hex
        ws = websocket.create_connection(
            self.url.replace("http", "ws", 1)
            + f"/api/kernels/{k['id']}/channels?session_id={sid}",
            header=[f"X-XSRFToken: {self.h['X-XSRFToken']}",
                    "Cookie: " + "; ".join(f"{c.name}={c.value}"
                                           for c in self.s.cookies)],
            timeout=timeout)
        mid = uuid.uuid4().hex
        ws.send(json.dumps({
            "header": {"msg_id": mid, "username": "aprl", "session": sid,
                       "msg_type": "execute_request", "version": "5.3",
                       "date": datetime.datetime.now(
                           datetime.timezone.utc).isoformat()},
            "parent_header": {}, "metadata": {}, "channel": "shell",
            "content": {"code": code, "silent": False, "store_history": False,
                        "user_expressions": {}, "allow_stdin": False,
                        "stop_on_error": True}}))
        out, ok = [], True
        try:
            while True:
                m = json.loads(ws.recv())
                if m.get("parent_header", {}).get("msg_id") != mid:
                    continue
                t, c = m["msg_type"], m["content"]
                txt = None
                if t == "stream":
                    txt = c["text"]
                elif t in ("execute_result", "display_data"):
                    txt = c["data"].get("text/plain", "") + "\n"
                elif t == "error":
                    ok = False
                    txt = "\n".join(c["traceback"]) + "\n"
                elif t == "status" and c["execution_state"] == "idle":
                    break
                if txt:
                    out.append(txt)
                    if echo:
                        print(txt, end="", flush=True)
        finally:
            ws.close()
            self.s.delete(f"{self.url}/api/kernels/{k['id']}", headers=self.h,
                          timeout=60)
        return "".join(out), ok


def main():
    b = Board()
    cmd = sys.argv[1]
    if cmd == "put":
        b.put(sys.argv[2], sys.argv[3])
    elif cmd == "get":
        b.get(sys.argv[2], sys.argv[3])
    elif cmd == "run":
        with open(sys.argv[2], encoding="utf-8") as fh:
            code = fh.read()
        if len(sys.argv) > 3:
            code = f"import os\nos.chdir({sys.argv[3]!r})\n" + code
        _, ok = b.run(code)
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
