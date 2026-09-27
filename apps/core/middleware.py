"""
Middleware for CORS and Private Network Access (PNA) in iyou_baba.
Supports cross-satellite and loopback access for iyou_draw and ecosystem clients.
"""

from django.http import HttpResponse


class CorsAndPnaMiddleware:
    """
    Emits CORS and Private Network Access (PNA) headers for /api/v1/ endpoints.
    Allows iyou_draw and other ecosystem satellites to consume APIs across local and mesh origins.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        is_api = request.path.startswith("/api/v1/")

        if is_api and request.method == "OPTIONS":
            response = HttpResponse(status=204)
            self._apply_cors_headers(response)
            return response

        response = self.get_response(request)

        if is_api:
            self._apply_cors_headers(response)

        return response

    def _apply_cors_headers(self, response):
        response["Access-Control-Allow-Origin"] = "*"
        response["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        response["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Requested-With, Origin, Accept"
        response["Access-Control-Allow-Private-Network"] = "true"
