from .token import generate_token, verify_token

class WebSessionTokenMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        if not request.path.startswith('/api/'):
            token = request.session.get('web_api_token')
            payload = verify_token(token) if token else None

            if not isinstance(payload, dict) or payload.get('type') != 'webapplication':
                request.session['web_api_token'] = generate_token(
                    token_type='webapplication'
                )
                request.session.set_expiry(86400)

        return self.get_response(request)