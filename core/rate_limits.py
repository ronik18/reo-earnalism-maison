"""Contract-defined member, auth and public rate policies, using the existing SQL counters."""
import json
import ipaddress
import re
from functools import lru_cache
from django.conf import settings
from django.db import DatabaseError
from core.api import DomainError,problem,json_body

MEMBER_POLICIES={'member_read','member_write','progress','sync','media_grant','checkout'}
PUBLIC_AUTH_POLICIES={'authentication','registration','email_action'}
# Anonymous-capable reads, keyed by the trusted client IP (plus member for search when signed in).
PUBLIC_POLICIES={'public_read','search','funnel_event'}


@lru_cache(maxsize=1)
def _operations():
    contract=json.loads((settings.BASE_DIR/'contracts/openapi.yaml').read_text())
    rules=[]
    for path,operations in contract['paths'].items():
        expression='^/api/v1'+re.sub(r'\{[^}]+\}',r'[^/]+',path)+'$'
        for method,operation in operations.items():
            if not isinstance(operation,dict):continue
            policy=operation.get('x-rate-limit',{}).get('policy')
            if policy in MEMBER_POLICIES or policy in PUBLIC_POLICIES or (path.startswith('/auth/') and policy in PUBLIC_AUTH_POLICIES):
                rules.append((re.compile(expression),method.upper(),policy,contract['x-rate-policies'][policy]))
    return rules


AUTH_FORM_PATH=r'/(?:en|bn)/(sign-in|sign-up|password-reset|email-sign-in|independent-account)/'
AUTH_FORM_ALIASES={'sign-in':'login','sign-up':'register','password-reset':'password-resets/request','email-sign-in':'email-links/request','independent-account':'account-capacity'}
# (method, request path, contract path, who). A server-rendered page and the JSON API
# that serves the same content share one contract budget. 'anonymous' applies only to
# signed-out requests; signed-in variants are added here when their policy is defined.
POLICY_ALIASES=[
    ('GET',r'/api/v1/catalog','/api/v1/search','any'),  # Same view as /search (preflight S14).
    ('GET',r'/(?:en|bn)/(?:search|explore)/','/api/v1/search','any'),  # SSR catalog/search, same query surface.
    ('GET',r'/(?:en|bn)/listen/[^/]+/preview/','/api/v1/content/audio-previews/page','any'),
    ('GET',r'/(?:en|bn)/play/[^/]+/preview/','/api/v1/content/audio-previews/page','any'),
    ('GET',r'/(?:en|bn)/read/[^/]+/(?:[^/]+/)?','/api/v1/content/previews/page','anonymous'),
]


def _policy_path(request):
    # SSR forms and JSON APIs share one budget, not parallel ways around it.
    match=re.fullmatch(AUTH_FORM_PATH,request.path)
    if match and request.method=='POST':return '/api/v1/auth/'+AUTH_FORM_ALIASES[match[1]]
    user=getattr(request,'user',None);signed_in=bool(user is not None and user.is_authenticated)
    for method,expression,target,who in POLICY_ALIASES:
        if (method==request.method and re.fullmatch(expression,request.path)
            and (who=='any' or (who=='anonymous')!=signed_in)):return target
    return request.path


FORM_MODES={'sign-in':'sign-in','sign-up':'sign-up','password-reset':'reset','email-sign-in':'email-link','independent-account':'independent'}


def _web_form_problem(error,request):
    """Server-rendered pages get a readable page, not raw problem JSON."""
    match=re.fullmatch(AUTH_FORM_PATH,request.path)
    if match:
        if error.code!='rate_limited':return None
        from web.views import page,error_locale
        return page(request,error_locale(request),'web/auth.html',status=error.status,auth_mode=FORM_MODES[match[1]],error_key='sign_in_rate_limited')
    if request.path.startswith('/api/') or error.code not in {'rate_limited','client_context_unavailable'}:return None
    from web.views import error_page,error_locale
    response=error_page(request,error_locale(request),error.code,error.status)
    response['Retry-After']='2'
    return response


def _policy(request):
    for expression,method,name,policy in _operations():
        if method==request.method and expression.fullmatch(_policy_path(request)):return name,policy
    return None,None


def _client_ip(request):
    # Only OriginMiddleware may attest a production identity. Raw CF/forwarding
    # headers and the proxy peer address are never a substitute for that attestation.
    value=getattr(request,'trusted_client_ip',None)
    if value is None and settings.LOCAL:value=request.META.get('REMOTE_ADDR')
    try:address=ipaddress.ip_address(value)
    except (ValueError,TypeError):return None
    return client_network(address)


def client_network(address):
    """Rate identity for one client network: an IPv4 address, or the IPv6 /64 it sits in.

    One IPv6 subscriber is normally given a whole /64, so per-address keys could be
    rotated through millions of free addresses. IPv4-mapped IPv6 is the IPv4 client.
    """
    if address.version==6 and address.ipv4_mapped is not None:address=address.ipv4_mapped
    if address.version==4:return str(address)
    return str(ipaddress.ip_network(str(address)+'/64',strict=False))


RATE_CLEANUP_BATCH=1000
RATE_CLEANUP_SECONDS=5


def cleanup_expired_rate_buckets(batch=RATE_CLEANUP_BATCH,max_seconds=RATE_CLEANUP_SECONDS,clock=None):
    """Delete expired rate windows in bounded batches until none remain or the time budget is spent."""
    import time
    from accounts.services import cleanup_rate_buckets
    clock=clock or time.monotonic
    started=clock();deleted=0
    while True:
        count=cleanup_rate_buckets(limit=batch).get('deleted',0);deleted+=count
        if count<batch:return {'deleted':deleted,'time_budget_exhausted':False}
        if clock()-started>=max_seconds:return {'deleted':deleted,'time_budget_exhausted':True}


def _public_auth_limit(request,name,policy):
    from accounts.services import check_rate
    from accounts.models import normalize_email_address
    identity=_client_ip(request)
    if identity is None:raise DomainError('client_context_unavailable','A validated client network identity is required. Please retry.',503)
    # Extra IP-wide limits prevent rotating destinations to bypass email/identity buckets.
    count=3 if name=='registration' else 20 if name=='email_action' else 30
    metadata=check_rate('public_'+name+'_ip',identity,count,3600)
    if name=='registration':return metadata
    try:
        if request.path.startswith('/api/v1/'):data=json_body(request)
        else:
            if len(request.body)>262144:raise DomainError('payload_too_large','The request exceeds256KiB.',413)
            data=request.POST
    except DomainError as error:error.rate_limit=metadata;raise
    email=data.get('email')
    if not isinstance(email,str):return metadata
    email=normalize_email_address(email)
    identifier=email+(':ip:'+identity if name=='authentication' else '')
    return check_rate('public_'+name+'_identity',identifier,policy['requests'],policy['window_seconds'])


def _public_read_limit(request,name,policy):
    from accounts.services import check_rate
    client_ip=_client_ip(request)
    if client_ip is None:raise DomainError('client_context_unavailable','A validated client network identity is required. Please retry.',503)
    identifier='ip:'+client_ip
    if name=='search' and request.user.is_authenticated:identifier='member:'+str(request.user.public_id)+':ip:'+client_ip
    return check_rate('api_'+name,identifier,policy['requests'],policy['window_seconds'])


def limit_public_search(request):
    """Count one catalogue search of another kind (an agent's tool call at /mcp) against the same per-network budget as
    /api/v1/search, so that it is no way around it. Raises rate_limited when the budget is spent."""
    policy=next(policy for expression,method,name,policy in _operations() if method=='GET' and name=='search' and expression.fullmatch('/api/v1/search'))
    try:return _public_read_limit(request,'search',policy)
    except DomainError as error:
        metadata=getattr(error,'rate_limit',None)
        if metadata:error.retry_after=metadata['reset']  # raised in a view, so the middleware cannot add it
        raise


class MemberRateLimitMiddleware:
    def __init__(self,get_response):self.get_response=get_response
    def __call__(self,request):
        name,policy=_policy(request)
        public_auth=name in PUBLIC_AUTH_POLICIES and _policy_path(request).startswith('/api/v1/auth/')
        public_read=name in PUBLIC_POLICIES
        if not name or (not public_auth and not public_read and not request.user.is_authenticated):return self.get_response(request)
        try:
            if public_auth:metadata=_public_auth_limit(request,name,policy)
            elif public_read:metadata=_public_read_limit(request,name,policy)
            else:
                identifier='member:'+str(request.user.public_id)
                if 'device' in policy['scope']:
                    identifier+=':device:'+str(getattr(getattr(request,'device',None),'pk',None) or request.session.get('device_id','unbound'))
                if 'IP' in policy['scope']:
                    client_ip=_client_ip(request)
                    if client_ip is None:raise DomainError('client_context_unavailable','A validated client network identity is required. Please retry.',503)
                    identifier+=':ip:'+client_ip
                from accounts.services import check_rate
                metadata=check_rate('api_'+name,identifier,policy['requests'],policy['window_seconds'])
        except DomainError as error:
            response=_web_form_problem(error,request) or problem(error,request);metadata=getattr(error,'rate_limit',None)
        except DatabaseError:
            return problem(DomainError('temporarily_unavailable','Please retry this operation.',503),request)
        else:response=self.get_response(request)
        # A shared-cacheable 200 must not carry one client's counters to every edge reader.
        if metadata and not (public_read and response.status_code==200 and 'public' in response.get('Cache-Control','').lower()):
            response['RateLimit-Limit']=str(metadata['limit'])
            response['RateLimit-Remaining']=str(metadata['remaining'])
            response['RateLimit-Reset']=str(metadata['reset'])
            if response.status_code==429:response['Retry-After']=str(metadata['reset'])
        return response
