from django.db import connection
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    """Return service health and database connectivity status."""
    db_status = 'connected'
    http_status = status.HTTP_200_OK

    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
    except Exception:
        db_status = 'unavailable'
        http_status = status.HTTP_503_SERVICE_UNAVAILABLE

    return Response(
        {
            'status': 'ok' if db_status == 'connected' else 'degraded',
            'service': 'AI-Driven Business Intelligence Dashboard API',
            'version': '0.1.0',
            'database': db_status,
            'timestamp': timezone.now().isoformat(),
        },
        status=http_status,
    )
