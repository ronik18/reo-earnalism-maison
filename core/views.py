"""Public, cookie-free first-party endpoints."""
import json
from datetime import date

from django.views.decorators.csrf import csrf_exempt

from . import funnel
from .api import DomainError, api_response, json_body, json_endpoint

MAX_BODY = 4096


@csrf_exempt
@json_endpoint(methods=('POST',), auth=False)
def funnel_events(request):
    """Count anonymous funnel events. Never reads request.user or the session; sets no cookie."""
    if not funnel.same_origin(request):
        raise DomainError('origin_forbidden', 'Use this site itself.', 403)
    kind = request.content_type
    if kind not in ('application/json', 'text/plain'):
        raise DomainError('unsupported_media_type', 'Send JSON.', 415)
    if len(request.body) > MAX_BODY:
        raise DomainError('payload_too_large', 'The request exceeds 4 KiB.', 413)
    try:
        data = json.loads(request.body)
    except ValueError:
        raise DomainError('invalid_json', 'The body is not valid JSON.', 400) from None
    events = funnel.validate_batch(data)
    region = funnel.region_for(request)
    if funnel.may_count(request, region):
        funnel.record(funnel.published_titles(events), region=region, day=date.today())
    return api_response({}, 204)


@json_endpoint(methods=('PUT',), verified=False)
def pass_interest(request):
    """Save the signed-in member's one answer to the Pass question; a second PUT replaces it."""
    from .models import PassInterest
    data = json_body(request, {'choice', 'notify'}, ['choice', 'notify'])
    if data['choice'] not in ('audio', 'parts', 'both', 'neither') or not isinstance(data['notify'], bool):
        raise DomainError('validation_error', 'Choose audio, parts, both or neither, and say whether to email you.', 422)
    PassInterest.objects.update_or_create(user=request.user, defaults={'choice': data['choice'], 'notify': data['notify']})
    return api_response({}, 204)
