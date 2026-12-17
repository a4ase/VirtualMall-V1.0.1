
from django.shortcuts import render


def custom_400(request, exception):
    return render(request, 'error.html', {
        'error_code': 400,
        'error_title': 'Bad Request',
        'error_message': 'Your request could not be processed.'
    }, status=400)


def custom_403(request, exception):
    return render(request, 'error.html', {
        'error_code': 403,
        'error_title': 'Access Denied',
        'error_message': 'You do not have permission to access this page.'
    }, status=403)


def custom_404(request, exception):
    return render(request, 'error.html', {
        'error_code': 404,
        'error_title': 'Page Not Found',
        'error_message': 'The page you are looking for does not exist.'
    }, status=404)


def custom_500(request):
    return render(request, 'error.html', {
        'error_code': 500,
        'error_title': 'Internal Server Error',
        'error_message': 'Something went wrong. Please try again later.'
    }, status=500)
