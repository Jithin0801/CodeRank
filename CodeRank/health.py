"""Health endpoints for Docker and Kubernetes probes."""
from django.db import connection
from django.http import JsonResponse


def live(request):
    """Liveness: the process answers. No DB check, or a DB outage would restart every pod."""
    return JsonResponse({'status': 'ok'})


def ready(request):
    """Readiness: can serve traffic, so the database must be reachable."""
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
    except Exception:
        return JsonResponse({'status': 'database unavailable'}, status=503)
    return JsonResponse({'status': 'ok'})
