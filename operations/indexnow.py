"""IndexNow: tell Bing and the other IndexNow search engines when public pages change.

The key is public by design: IndexNow checks that https://<host>/<key>.txt returns it, which proves the
submitter controls the host. It is not a credential and grants nothing but a crawl hint.

Submissions go through the outbox (kind 'indexnow_submit'), so the maintenance cron sends them, retries
provider failures on the usual schedule and never blocks a publication. Local builds never submit.
"""
import hashlib
import http.client
import json
import ssl
import time
from urllib.parse import urlsplit

from django.conf import settings
from django.http import HttpResponse
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_safe

from core.api import DomainError

# Replaced 24 Dec 2026: the first key was submitted before its file was deployed, and IndexNow kept refusing it
# (403) without fetching the file again. Deploy the web service (which serves the file) before the cron (which sends it).
KEY = "de0dbd643377d49d3ae6a0cd2de67470"
API_HOST = "api.indexnow.org"
MAX_URLS = 10000  # IndexNow's limit per request
# Bump to submit the whole sitemap once more (for example after a change that opens many pages to indexing).
SITEMAP_GENERATION = 4  # 4: send everything again under the new key


def enabled():
    base = getattr(settings, "PUBLIC_BASE_URL", "") or ""
    return getattr(settings, "INDEXNOW_ENABLED", not settings.LOCAL) and base.startswith("https://")


def key():
    return getattr(settings, "INDEXNOW_KEY", "") or KEY


# Bing Webmaster Tools site verification for https://theearnalism.com/ (the file the owner downloaded,
# 23 Dec 2026). Like the IndexNow key, it is public by design and proves only control of the host.
BING_SITE_AUTH = '<?xml version="1.0"?>\n<users>\n\t<user>322D407C484ABE30C380DF0F4221EF76</user>\n</users>\n'


@require_safe
def bing_site_auth(request):
    response = HttpResponse(BING_SITE_AUTH, content_type="application/xml; charset=utf-8")
    response["Cache-Control"] = "public,max-age=86400"
    return response


@require_safe
def key_file(request):
    response = HttpResponse(key(), content_type="text/plain; charset=utf-8")
    response["Cache-Control"] = "public,max-age=86400"
    return response


def _queue(urls, dedupe_key, reason):
    from core.models import OutboxJob
    urls = sorted(dict.fromkeys(url for url in urls if url))[:MAX_URLS]
    if not enabled() or not urls:
        return {"status": "not_needed", "url_count": 0}
    _, created = OutboxJob.objects.get_or_create(dedupe_key=dedupe_key, defaults={
        "kind": "indexnow_submit", "payload": {"urls": urls, "reason": reason}, "not_before": timezone.now()})
    return {"status": "queued" if created else "already_queued", "url_count": len(urls)}


def queue_revision(revision):
    """The title page and its learning tracks, after a revision is published, replaced or withdrawn.
    A withdrawn page is submitted too: IndexNow asks for removed URLs so engines recrawl and drop them."""
    if not enabled():
        return {"status": "not_needed", "url_count": 0}  # no extra queries in a publication that will not submit
    from learning.models import Track
    from web.seo import absolute
    edition_id = revision.edition_id
    urls = [absolute(reverse("web:title", args=["en", edition_id]))]
    urls += [absolute(reverse("web:track", args=["en", track_id]))
             for track_id in Track.objects.filter(edition_id=edition_id, published=True).values_list("id", flat=True)]
    return _queue(urls, f"indexnow:revision:{revision.id}:{revision.state}:{revision.version}", "publication")


def queue_sitemap_once():
    """Submit every sitemap URL once per SITEMAP_GENERATION (the maintenance cron calls this each run)."""
    from core.models import OutboxJob
    dedupe_key = f"indexnow:sitemap:{SITEMAP_GENERATION}"
    if not enabled() or OutboxJob.objects.filter(dedupe_key=dedupe_key).exists():
        return {"status": "not_needed"}
    from types import SimpleNamespace
    from web.seo import sitemap_entries
    # Every active region lists the same titles (web.seo._sitemap_territory), so any one of them will do.
    request = SimpleNamespace(territory=settings.MAISON_PUBLICATION_TERRITORIES[0])
    return _queue([loc for loc, _ in sitemap_entries(request)], dedupe_key, "sitemap")


def submit(payload):
    """POST one recorded batch to IndexNow. 200 and 202 are accepted; 429 and 5xx retry; other answers stop."""
    if not enabled():
        raise DomainError("provider_not_enabled", "IndexNow is not enabled in this build.", 409)
    host = urlsplit(settings.PUBLIC_BASE_URL).netloc
    urls = [url for url in payload.get("urls", []) if urlsplit(url).netloc == host][:MAX_URLS]
    if not urls:
        return {"status": "nothing_to_submit", "url_count": 0}
    body = json.dumps({"host": host, "key": key(), "keyLocation": f"https://{host}/{key()}.txt", "urlList": urls},
                      separators=(",", ":")).encode()
    deadline = time.monotonic() + 10
    connection = http.client.HTTPSConnection(API_HOST, timeout=5, context=ssl.create_default_context())
    try:
        connection.request("POST", "/indexnow", body=body,
                           headers={"Content-Type": "application/json; charset=utf-8", "Accept": "application/json"})
        response = connection.getresponse()
        response.read(65536)
        if time.monotonic() > deadline:
            raise TimeoutError()
    except (OSError, TimeoutError, http.client.HTTPException) as exc:
        raise DomainError("provider_outcome_unknown", "IndexNow did not answer; the outbox will retry.", 503) from exc
    finally:
        connection.close()
    if response.status in (200, 202):
        return {"status": "accepted", "http_status": response.status, "url_count": len(urls),
                "batch_sha256": hashlib.sha256(body).hexdigest()}
    if response.status == 429 or response.status >= 500:
        raise DomainError("provider_rate_limited" if response.status == 429 else "provider_request_failed",
                          "IndexNow asked us to retry later.", 503)
    error = DomainError("provider_not_qualified", "IndexNow refused the submission (key or URL check).", 409)
    error.provider_http_status = response.status
    raise error
