from rest_framework.permissions import BasePermission
from rest_framework.exceptions import AuthenticationFailed

from api.token import verify_token


class TokenBasedAuthentication(BasePermission):

    def has_permission(self, request, view):

        auth_header = request.headers.get('Authorization', '')

        if not auth_header.startswith('Bearer '):
            raise AuthenticationFailed("Token is missing.")

        token = auth_header.split(' ', 1)[1]

        payload = verify_token(token)

        if not isinstance(payload, dict):
            raise AuthenticationFailed(payload)

        request.user_id = payload['user_id']

        return True

class WebSessionTokenPermission(BasePermission):

    def has_permission(self, request, view):
        token = request.session.get('web_api_token')

        if not token:
            raise AuthenticationFailed("Web session token is missing.")

        payload = verify_token(token)

        if not isinstance(payload, dict) or payload.get('type') != 'webapplication':
            raise AuthenticationFailed("Invalid web session.")

        return request.method in ('GET', 'HEAD', 'OPTIONS')
    
class WebMobilePermission(BasePermission):

    def has_permission(self, request, view):

        if request.method not in ('GET', 'HEAD', 'OPTIONS'):
            return False

        auth_header = request.headers.get('Authorization', '')

        if auth_header.startswith('Bearer '):
            payload = verify_token(auth_header.split(' ', 1)[1])

            if isinstance(payload, dict) and payload.get('type') == 'mobileapplication':
                request.user_id = payload.get('user_id')
                return True

        token = request.session.get('web_api_token')
        payload = verify_token(token) if token else None

        return (
            isinstance(payload, dict)
            and payload.get('type') == 'webapplication'
        )