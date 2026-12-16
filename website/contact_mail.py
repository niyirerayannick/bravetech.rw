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
    if delivered:
        send_inquiry_confirmation_email(inquiry)
    return delivered


def send_inquiry_confirmation_email(inquiry):
    context = {'inquiry': inquiry}
    message = EmailMultiAlternatives(
        subject=f'We received your message — BraveTech (BT-{inquiry.pk})',
        body=render_to_string('website/email/inquiry_confirmation.txt', context),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[inquiry.email],
        reply_to=[settings.CONTACT_RECIPIENT_EMAIL],
    )
    message.attach_alternative(
        render_to_string('website/email/inquiry_confirmation.html', context),
        'text/html',
    )
    try:
        sent = message.send(fail_silently=False) == 1
    except Exception:
        logger.exception('Contact confirmation email failed for inquiry %s', inquiry.pk)
        return False
    if not sent:
        logger.error('Contact confirmation email was not accepted for inquiry %s', inquiry.pk)
    return sent
