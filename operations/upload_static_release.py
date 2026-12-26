"""Upload a prepared static release to the public bucket, create-only, then check every file over the public host.

    python3 -I operations/upload_static_release.py .local/public-assets https://assets-maison.theearnalism.com

Step "upload it" of the static release rule (docs/PROJECT_STATE.md §7), after `manage.py prepare_public_assets`.
A file already in the bucket is never written over. Exits 1 if any upload or check fails: do not set STATIC_RELEASE_ID then.
The Cloudflare token is read from CLOUDFLARE_API_TOKEN; behind a proxy that adds the credential, leave it unset.
"""
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote

API = "https://api.cloudflare.com/client/v4"
BUCKET = "reo-earnalism-maison-public"
CACHE = "public, max-age=31536000, immutable"


def call(url, method="GET", data=None, headers=None):
    request = urllib.request.Request(url, data=data, method=method, headers={"User-Agent": "release-upload", **(headers or {})})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read(), response.headers


def main(tree, host, call=call):
    with open(f"{tree}/manifest.json") as file:
        manifest = json.load(file)
    release, assets, host = manifest["release_id"], manifest["assets"], host.rstrip("/")
    auth = {"Authorization": f"Bearer {os.environ.get('CLOUDFLARE_API_TOKEN', 'proxy-injected')}"}
    account = json.loads(call(f"{API}/accounts", headers=auth)[0])["result"][0]["id"]

    def upload(asset):
        with open(f"{tree}/collected/{asset['path']}", "rb") as file:
            body = file.read()
        if hashlib.sha256(body).hexdigest() != asset["sha256"]:
            return f"error {asset['path']} is not the file the manifest names"
        url = f"{API}/accounts/{account}/r2/buckets/{BUCKET}/objects/{quote(f'static/{release}/' + asset['path'])}"
        for attempt in range(3):
            try:
                call(url, "PUT", body, {**auth, "Content-Type": asset["content_type"], "Cache-Control": CACHE, "If-None-Match": "*"})
                return "created"
            except urllib.error.HTTPError as error:
                if error.code in (409, 412):
                    return "existing"
                if attempt == 2 or error.code < 429:
                    return f"error {error.code} {asset['path']} {error.read()[:200]}"
            except OSError as error:
                if attempt == 2:
                    return f"error {asset['path']} {error}"

    def verify(asset):
        for attempt in range(3):
            try:
                body, headers = call(f"{host}/static/{release}/{quote(asset['path'])}")
            except OSError as error:
                if attempt == 2:
                    return f"{asset['path']}: {error}"
                continue
            wrong = [name for name, good in (("sha", hashlib.sha256(body).hexdigest() == asset["sha256"]),
                                             ("length", len(body) == asset["bytes"]),
                                             ("type", headers.get("Content-Type") == asset["content_type"]),
                                             ("cache", headers.get("Cache-Control") == CACHE)) if not good]
            return f"{asset['path']}: {wrong} {headers.get('Content-Type')} {headers.get('Cache-Control')}" if wrong else None

    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(upload, assets))
    errors = [result for result in results if result.startswith("error")]
    print("release", release, "files", len(assets), "created", results.count("created"), "existing", results.count("existing"), "errors", len(errors))
    if errors:
        print(*errors[:10], sep="\n")
        return 1
    with ThreadPoolExecutor(8) as pool:
        bad = [result for result in pool.map(verify, assets) if result]
    print("verified", len(assets) - len(bad), "of", len(assets))
    print(*bad[:10], sep="\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
