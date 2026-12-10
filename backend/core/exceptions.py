from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    """Return consistent JSON error payloads across all API endpoints."""
    response = exception_handler(exc, context)
    if response is None:
        return None

    detail = response.data
    if isinstance(detail, dict) and 'detail' in detail:
        message = str(detail['detail'])
    elif isinstance(detail, list) and detail:
        message = str(detail[0])
    else:
        message = 'Request validation or processing error.'

    response.data = {
        'error': message,
        'details': detail,
        'status_code': response.status_code,
    }
    return response
