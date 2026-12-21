from .models import Notification_db

def create_notification(recipients, title, message, category, target_url='', recipient_field='recipient'):
    if not recipients:
        return

    allowed_fields = ('recipient', 'recipient_vendor', 'recipient_customer')
    if recipient_field not in allowed_fields:
        raise ValueError("Invalid notification recipient field")

    if not isinstance(recipients, (list, tuple)):
        recipients = [recipients]

    notifications = [
        Notification_db(
            **{recipient_field: recipient},
            title=title,
            message=message,
            category=category,
            target_url=target_url
        )
        for recipient in recipients
    ]

    Notification_db.objects.bulk_create(notifications)