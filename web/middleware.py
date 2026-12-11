"""Keep old localized links usable without maintaining a second reader journey."""
from django.http import HttpResponseRedirect


class UnifiedJourneyMiddleware:
    def __init__(self,get_response):self.get_response=get_response
    def __call__(self,request):
        if request.path_info.startswith('/bn/'):
            # Preserve action tokens, query filters and POST bodies. Never cache
            # token-bearing compatibility redirects or consume actions here.
            destination='/en/'+request.path_info[4:]+('?' + request.META['QUERY_STRING'] if request.META.get('QUERY_STRING') else '')
            response=HttpResponseRedirect(destination,status=302 if request.method in ('GET','HEAD') else 307)
            response['Cache-Control']='private, no-store, max-age=0'
            response['Referrer-Policy']='strict-origin'
            return response
        return self.get_response(request)


IN_APP_TOKEN='EarnalismApp/'
IN_APP_GOOGLE_AUTH='/api/v1/auth/google'
IN_APP_BLOCKED_API=('/api/v1/commerce/orders','/api/v1/commerce/subscriptions','/api/v1/commerce/mandates')


class InAppMiddleware:
    """Mark requests from the Earnalism store apps and keep every purchase path closed to them.

    The apps are reader apps: members subscribe on the website. The native shell appends EarnalismApp/<version> to
    the user agent. Pages hide purchase links when request.in_app is set, and creating an order, subscription or
    mandate is refused here even if a stale link or a hand-made request tries.
    """
    def __init__(self,get_response):self.get_response=get_response
    def __call__(self,request):
        request.in_app=IN_APP_TOKEN in request.META.get('HTTP_USER_AGENT','')
        path=request.path_info.rstrip('/')
        # Google refuses sign-in inside embedded web views, so the app offers email sign-in only.
        blocked=path.startswith(IN_APP_GOOGLE_AUTH) or (request.method=='POST' and path.startswith(IN_APP_BLOCKED_API))
        if request.in_app and blocked:
            from django.http import JsonResponse
            response=JsonResponse({'type':'about:blank','title':'Not available in the app','status':403,
                                   'code':'in_app_unavailable'},status=403,content_type='application/problem+json')
            response['Cache-Control']='private, no-store, max-age=0'
            return response
        return self.get_response(request)
