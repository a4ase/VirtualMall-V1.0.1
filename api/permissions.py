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
