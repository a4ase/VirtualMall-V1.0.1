import base64
import json
import time
import hmac
import hashlib

from django.conf import settings


SECRET_KEY = "django-insecure-6q=rfdfro(ul^z!t@h0s65gmd&c^1#!*^q#3(he+#w-zk%i+h!"
API_KEY = "p44-5-Mwf7lhiXQN0C8GYlogRAdnqgPYVWx2d-uNbgU"


def generate_token(user_id):
    payload = {
        'user_id': user_id,
        'exp': int(time.time()) + 86400,
        'project': 'virtualmall',
        'type': 'mobileapplication'
    }

    json_payload = json.dumps(payload).encode('utf-8')

    encoded_payload = base64.urlsafe_b64encode(
        json_payload
    ).decode('utf-8').rstrip('=')

    signature = hmac.new(
        SECRET_KEY.encode('utf-8'),
        (encoded_payload + API_KEY).encode('utf-8'),
        hashlib.sha256
    ).hexdigest()

    token = f'{encoded_payload}.{signature}'

    return token


def verify_token(token):
    try:
        encoded_payload, signature = token.split('.')

        expected_signature = hmac.new(
            SECRET_KEY.encode('utf-8'),
            (encoded_payload + API_KEY).encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(signature, expected_signature):
            return 'Invalid signature'

        padding = '=' * (-len(encoded_payload) % 4)

        json_payload = base64.urlsafe_b64decode(
            encoded_payload + padding
        ).decode('utf-8')

        payload = json.loads(json_payload)

        if time.time() > payload['exp']:
            return 'Token expired'

        return payload

    except Exception:
        return 'Invalid token'




