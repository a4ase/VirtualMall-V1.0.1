from app.models import Vendor_db


def vendor_context(request):
    """
    Injects the currently logged-in vendor into every template context
    so {{ vendor }} is available in the base template across all pages.
    """
    vendor_id = request.session.get('vendor_id')
    if vendor_id:
        try:
            vendor = Vendor_db.objects.get(id=vendor_id, is_active=True)
            return {'vendor': vendor}
        except Vendor_db.DoesNotExist:
            pass
    return {'vendor': None}