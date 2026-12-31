from django_prometheus.exports import ExportToDjangoView


class InternalMetricsMiddleware:
    """Serve /metrics before CommonMiddleware so pod-IP scrapes skip ALLOWED_HOSTS."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path == "/metrics" and request.method == "GET":
            return ExportToDjangoView(request)
        return self.get_response(request)
