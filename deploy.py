#!/usr/bin/env python3
"""One-command deployment of the IPC web UI to the camera.

Usage:  python3 deploy.py [camera_ip]        (default 192.168.1.12)

What it does (all additive & reversible):
  1. serves this folder over HTTP on port 8899 (temporary)
  2. telnets to the camera (root/jvbzd - vendor default, documented)
  3. downloads index.html      -> /etc/conf.d/jovision/webui/index.html
  4. downloads hook/startup.sh -> /etc/conf.d/startup.sh (+x, syntax check)
  5. bind-mounts the webui dir over /progs/html/_notes  (old UI untouched)
  6. verifies http://<camera>/_notes/ serves the UI
"""
import http.server, socket, socketserver, threading, time, sys, os, re
import urllib.request

CAM   = sys.argv[1] if len(sys.argv) > 1 else "192.168.1.12"
PORT  = 8899
ROOT  = os.path.dirname(os.path.abspath(__file__))
USER, PASS = "root", "jvbzd"

def log(msg): print(f"[deploy] {msg}")

# --- 0. locate our own LAN IP (as seen by the camera) -------------------
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.connect((CAM, 80)); LOCIP = s.getsockname()[0]; s.close()
log(f"local IP: {LOCIP}, camera: {CAM}")

# --- 1. temporary HTTP server -------------------------------------------
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def log_message(self, *a): pass
httpd = socketserver.TCPServer(("0.0.0.0", PORT), H)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
log(f"serving {ROOT} on :{PORT}")

# --- 2. telnet helper ----------------------------------------------------
class Tn:
    def __init__(self):
        self.s = socket.create_connection((CAM, 23), timeout=8)
        self.s.settimeout(3.0)
    def rd(self, t=3.0):
        self.s.settimeout(t); out = b""
        try:
            while True:
                d = self.s.recv(4096)
                if not d: break
                out += d
        except socket.timeout:
            pass
        return out
    def send(self, line): self.s.sendall(line.encode() + b"\r\n")
    def run(self, cmd, tmo=8.0):
        self.send(cmd + " ; echo __DONE__")
        out = self.rd(tmo).decode(errors="replace")
        # cut echoed command + trailing marker/prompt
        return out
    def close(self):
        try: self.s.close()
        except Exception: pass

t = Tn()
time.sleep(0.6); t.rd(2.5)
t.send(USER); r = t.rd(3)
if b"assword" in r.lower():
    t.send(PASS); t.rd(3)
t.send("echo __READY__"); r = t.rd(3)
if b"__READY__" not in r:
    print("[-] could not get shell"); sys.exit(1)
log("telnet shell OK")

# --- 3-5. install ---------------------------------------------------------
steps = [
    ("mkdir webui dir",        "mkdir -p /etc/conf.d/jovision/webui"),
    ("upload index.html",      f"wget -q -O /etc/conf.d/jovision/webui/index.html http://{LOCIP}:{PORT}/index.html && echo UP1_OK"),
    ("upload telnetctl.cgi",   f"wget -q -O /etc/conf.d/jovision/webui/telnetctl.cgi http://{LOCIP}:{PORT}/telnetctl.cgi && chmod +x /etc/conf.d/jovision/webui/telnetctl.cgi && echo UP3_OK"),
    ("upload hook",            f"wget -q -O /etc/conf.d/startup.sh http://{LOCIP}:{PORT}/hook/startup.sh && echo UP2_OK"),
    ("chmod + syntax check",   "chmod +x /etc/conf.d/startup.sh && sh -n /etc/conf.d/startup.sh && echo HOOK_SYNTAX_OK"),
    ("sizes",                  "ls -la /etc/conf.d/startup.sh /etc/conf.d/jovision/webui/index.html"),
    ("bind mount webui",      "mountpoint /progs/html/_notes >/dev/null 2>&1 || mount /etc/conf.d/jovision/webui /progs/html/_notes; mountpoint /progs/html/_notes && echo MOUNT_OK"),
]
must_have = {"upload index.html": "UP1_OK", "upload hook": "UP2_OK", "upload telnetctl.cgi": "UP3_OK",
             "chmod + syntax check": "HOOK_SYNTAX_OK", "bind mount webui": "MOUNT_OK"}
for label, cmd in steps:
    out = t.run(cmd, tmo=15)
    print(f"--- {label} ---\n{out.strip()}")
    if label in must_have and must_have[label] not in out:
        print(f"[-] step failed: {label}"); t.close(); httpd.shutdown(); sys.exit(1)
t.send("exit"); time.sleep(0.3); t.close()
httpd.shutdown()
log("camera-side install complete")

# --- 6. external verification -------------------------------------------
time.sleep(1)
try:
    body = urllib.request.urlopen(f"http://{CAM}/_notes/", timeout=8).read().decode(errors="replace")
    ok = ("IPC Console" in body) and ("webdevinfo" in body)
    log(f"GET /_notes/ -> {'OK, UI served!' if ok else 'unexpected content'}")
    sys.exit(0 if ok else 1)
except Exception as e:
    print(f"[-] verification failed: {e}"); sys.exit(1)
