import logging
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import timezone
from .models import Inquiry

logger = logging.getLogger(__name__)


def send_inquiry_email(inquiry):
    context = {'inquiry': inquiry}
    subject = f'[BraveTech Website] New Inquiry — {inquiry.get_subject_display()}'
    message = EmailMultiAlternatives(
        subject=subject,
        body=render_to_string('website/email/inquiry.txt', context),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[settings.CONTACT_RECIPIENT_EMAIL],
        reply_to=[inquiry.email],
    )
    message.attach_alternative(render_to_string('website/email/inquiry.html', context), 'text/html')
    try:
        delivered = message.send(fail_silently=False) == 1
    except Exception:
        delivered = False
        logger.error('Contact email delivery failed for inquiry %s', inquiry.pk)
    inquiry.delivery_status = Inquiry.DeliveryStatus.SENT if delivered else Inquiry.DeliveryStatus.FAILED
    inquiry.delivered_at = timezone.now() if delivered else None
    inquiry.save(update_fields=['delivery_status', 'delivered_at'])
    return delivered
