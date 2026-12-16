from django.conf import settings
from django.shortcuts import render
from django.utils.cache import patch_vary_headers
from .models import WebsiteSettings


class MaintenanceModeMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info
        if path.startswith(('/admin/', '/static/', '/media/')) or path in ('/healthz/', '/favicon.ico', '/contact/', '/contact/submit/') or path.startswith('/brand-media/'):
            return self.get_response(request)

        site = WebsiteSettings.current()
        forced = settings.FORCE_MAINTENANCE_MODE
        if (site.maintenance_mode_enabled or forced) and not (request.user.is_authenticated and request.user.is_superuser):
            temporary = site.maintenance_response_mode == WebsiteSettings.ResponseMode.TEMPORARY
            response = render(request, 'website/under_development.html', {'site': site}, status=503 if temporary else 200)
            response['Cache-Control'] = 'private, no-store, max-age=0'
            response['Pragma'] = 'no-cache'
            response['X-Robots-Tag'] = 'noindex, nofollow' if temporary else 'index, follow'
            if temporary:
                response['Retry-After'] = '3600'
            patch_vary_headers(response, ('Cookie',))
            return response
        return self.get_response(request)
