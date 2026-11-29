import hmac
from django.conf import settings
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from operations.runtime_role import runtime_role_is_owner

def problem(request, code, status=403):
    return JsonResponse({'type': 'about:blank', 'title': code.replace('_', ' ').capitalize(),
                         'status': status, 'code': code, 'detail': 'The request could not be completed.',
                         'request_id': request.request_id, 'retryable': status >= 500},
                        status=status, content_type='application/problem+json')

def csrf_failure(request, reason=''):
    return problem(request, 'csrf_failed')

@require_GET
def live(request):
    return JsonResponse({'status': 'ok', 'request_id': request.request_id})

def probe_authorized(request):
    """Constant-time X-Health-Probe check; bytes, so a non-ASCII header is refused, not a 500."""
    expected = settings.HEALTH_PROBE_SECRET
    received = request.headers.get('X-Health-Probe', '')
    return bool(expected) and hmac.compare_digest(received.encode('utf-8', 'surrogateescape'), expected.encode())

@require_GET
def ready(request):
    if not probe_authorized(request):
        return problem(request, 'probe_forbidden')
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
        executor = MigrationExecutor(connection)
        if executor.migration_plan(executor.loader.graph.leaf_nodes()):
            return problem(request, 'schema_not_ready', 503)
    except Exception:
        return problem(request, 'dependency_unavailable', 503)
    # Reported for the monitor, never a readiness failure (S31); null when unknown.
    try:
        owner = runtime_role_is_owner(connection)
    except Exception:
        owner = None
    return JsonResponse({'status': 'ok', 'request_id': request.request_id, 'runtime_role_is_owner': owner})

@require_GET
def security(request):
    """Monitor summary (spec section 7): probe secret like readiness, booleans/modes/counts only."""
    if not probe_authorized(request):
        return problem(request, 'probe_forbidden')
    from operations.security_summary import build_summary
    response = JsonResponse(build_summary())
    response['Cache-Control'] = 'private, no-store'
    return response
