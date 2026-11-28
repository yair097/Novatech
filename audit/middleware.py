import json
import logging
import uuid
from datetime import UTC, datetime

logger = logging.getLogger("audit")

API_PREFIX = "/api/"


def result_for_status(status_code):
    if 200 <= status_code < 300:
        return "allowed"
    if status_code in (401, 403):
        return "denied"
    if status_code == 404:
        return "not_found"
    return "error"


def authenticated_actor(response):
    context = getattr(response, "renderer_context", None) or {}
    drf_request = context.get("request")
    if drf_request is None:
        return None
    user = vars(drf_request).get("_user")
    if user is None or not user.is_authenticated:
        return None
    return user.get_username()


def object_id_for(request):
    match = getattr(request, "resolver_match", None)
    if match is None:
        return None
    try:
        return int(match.kwargs.get("pk"))
    except (TypeError, ValueError):
        return None


class AuditLogMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.path.startswith(API_PREFIX):
            try:
                self.record(request, response)
            except Exception:
                logger.error("audit event could not be recorded")
        return response

    def record(self, request, response):
        event = {
            "timestamp": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
            "request_id": str(uuid.uuid4()),
            "actor": authenticated_actor(response),
            "method": request.method,
            "path": request.path,
            "object_id": object_id_for(request),
            "status_code": response.status_code,
            "result": result_for_status(response.status_code),
        }
        logger.info(json.dumps(event, ensure_ascii=False))
