#!/usr/bin/env python3
"""Deploy TRAIL PASS app files to Cloudflare Pages (direct upload)."""
import base64
import json
import sys
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
sys.path.insert(0, "/tmp/pylibs")
from dynamic_credentials import add_surrogate_to_request, read_json_response
from blake3 import blake3

ACCOUNT = "861cce8145b26729606718d0a2bf1dc0"
PROJECT = "trail-pass"
API = "https://api.cloudflare.com/client/v4"
BASE = "/home/hatch/workspace/trail-pass-app"
# (url path, local file, content type, extension used in asset hash)
FILES = [
    ("/index.html", f"{BASE}/index.html", "text/html", "html"),
    ("/manifest.webmanifest", f"{BASE}/manifest.webmanifest", "application/manifest+json", "webmanifest"),
    ("/icons/apple-touch-icon.png", f"{BASE}/icons/apple-touch-icon.png", "image/png", "png"),
    ("/icons/icon-192.png", f"{BASE}/icons/icon-192.png", "image/png", "png"),
    ("/icons/icon-512.png", f"{BASE}/icons/icon-512.png", "image/png", "png"),
    ("/top.png", f"{BASE}/top.png", "image/png", "png"),
]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused")


def open_req(req):
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=90) as resp:
        return read_json_response(resp)


def call_account(method, path, data=None, content_type=None):
    headers = {}
    if content_type:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(API + path, data=data, headers=headers, method=method)
    add_surrogate_to_request(req, "custom.cloudflare", allowed_hosts=["api.cloudflare.com"])
    return open_req(req)


def call_jwt(method, path, payload, jwt):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={"Content-Type": "application/json",
                                          "Authorization": f"Bearer {jwt}"})
    return open_req(req)


def main():
    assets = []
    for url_path, local, ctype, ext in FILES:
        content = open(local, "rb").read()
        b64 = base64.b64encode(content)
        h = blake3(b64 + ext.encode()).hexdigest()[:32]
        assets.append((url_path, h, b64.decode(), ctype))
        print("asset:", url_path, h, len(content))

    tok = call_account("GET", f"/accounts/{ACCOUNT}/pages/projects/{PROJECT}/upload-token")
    jwt = tok["result"]["jwt"]
    print("upload-token ok")

    hashes = [a[1] for a in assets]
    missing = call_jwt("POST", "/pages/assets/check-missing", {"hashes": hashes}, jwt)
    miss = missing.get("result") or []
    print("missing:", miss)
    upload_payload = [{"key": h, "value": b64, "metadata": {"contentType": ctype}, "base64": True}
                      for (_, h, b64, ctype) in assets if h in miss]
    if upload_payload:
        up = call_jwt("POST", "/pages/assets/upload", upload_payload, jwt)
        print("upload:", up.get("success"))
    uh = call_jwt("POST", "/pages/assets/upsert-hashes", {"hashes": hashes}, jwt)
    print("upsert-hashes:", uh.get("success"))

    manifest = json.dumps({url_path: h for (url_path, h, _, _) in assets})
    boundary = "----deployboundary0123456789abcdef"
    body = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"manifest\"\r\n\r\n{manifest}\r\n"
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"branch\"\r\n\r\nmain\r\n"
        f"--{boundary}--\r\n"
    ).encode()
    dep = call_account("POST", f"/accounts/{ACCOUNT}/pages/projects/{PROJECT}/deployments",
                       data=body, content_type=f"multipart/form-data; boundary={boundary}")
    result = dep.get("result") or {}
    print("deployment success:", dep.get("success"), "url:", result.get("url"))


if __name__ == "__main__":
    main()
