"""Read existing Cloudflare R2 through its REST API using an existing scoped token."""
import json
import os
import re
from urllib.parse import quote, urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
from bounded_cache import CacheError


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, hdrs, newurl):
        return None


class CloudflareReader:
    def __init__(self, account, bucket):
        if not re.fullmatch(r"[a-f0-9]{32}", account) or not re.fullmatch(r"[a-z0-9-]{3,63}", bucket):
            raise CacheError("Invalid approved R2 account or bucket")
        self.base = f"https://api.cloudflare.com/client/v4/accounts/{account}/r2/buckets/{bucket}/objects"
        self.token = os.environ.get("CLOUDFLARE_R2_TOKEN")
        if not self.token:
            raise CacheError("No approved R2 credential in this runtime")
        self.opener = build_opener(NoRedirect())

    def _open(self, target):
        try:
            return self.opener.open(Request(target, headers={"Authorization": "Bearer " + self.token}), timeout=35)
        except OSError:
            raise CacheError("R2 read failed") from None

    def stat(self, key):
        with self._open(self.base + "?" + urlencode({"prefix": key})) as response:
            data = response.read(1024 * 1024 + 1)
        if len(data) > 1024 * 1024:
            raise CacheError("Unexpected R2 listing size")
        try:
            parsed = json.loads(data)
            obj = parsed["result"]
            if isinstance(obj, dict):
                obj = obj["objects"]
            matches = [item for item in obj if item["key"] == key]
            if parsed.get("success") is not True or len(matches) != 1:
                raise CacheError("R2 did not return one exact object")
            item = matches[0]
            return item["size"], item["storage_class"]
        except (KeyError, TypeError, ValueError):
            raise CacheError("Missing required R2 metadata") from None

    def open(self, key):
        return self._open(self.base + "/" + quote(key, safe="/"))
