from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status


def custom_exception_handler(exc, context):
    """
    Wraps DRF's default exception handler so every error response has
    a consistent shape:  {"error": "...", "detail": {...}}
    """
    response = exception_handler(exc, context)

    if response is not None:
        original = response.data
        if isinstance(original, dict) and 'error' in original:
            # already in our format (from @api_view functions)
            return response

        response.data = {
            'error': _summarise(original),
            'detail': original,
        }

    return response


def _summarise(data):
    if isinstance(data, str):
        return data
    if isinstance(data, list):
        return str(data[0]) if data else 'An error occurred.'
    if isinstance(data, dict):
        for key in ('detail', 'non_field_errors', 'error'):
            if key in data:
                v = data[key]
                return str(v[0]) if isinstance(v, list) else str(v)
        first = next(iter(data.values()), 'An error occurred.')
        return str(first[0]) if isinstance(first, list) else str(first)
    return 'An error occurred.'
