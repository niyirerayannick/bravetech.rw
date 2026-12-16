from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.test import Client
from django.db import transaction
from django.core.cache.backends.db import DatabaseCache
from django.test import TransactionTestCase
from django.core import mail
from unittest.mock import patch
from .models import Inquiry, SETTINGS_CACHE_KEY, WebsiteSettings


@override_settings(
    SECURE_PROXY_SSL_HEADER=('HTTP_X_FORWARDED_PROTO', 'https'),
    SECURE_SSL_REDIRECT=True,
    SECURE_REDIRECT_EXEMPT=[r'^healthz/$'],
    STORAGES={
        'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
        'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
    },
)
class ProxyRedirectTests(TestCase):
    def test_forwarded_https_maintenance_page_does_not_redirect(self):
        response = self.client.get('/', HTTP_X_FORWARDED_PROTO='https')
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('Location', response)

    def test_plain_http_redirects_to_same_https_path(self):
        response = self.client.get('/contact/?source=footer', HTTP_X_FORWARDED_PROTO='http')
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response['Location'], 'https://testserver/contact/?source=footer')

    def test_health_check_is_exempt_from_https_redirect(self):
        response = self.client.get('/healthz/', HTTP_X_FORWARDED_PROTO='http')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b'ok')

    def test_forwarded_https_does_not_canonicalize_www_host(self):
        response = self.client.get(
            '/contact/',
            HTTP_HOST='www.bravetech.rw',
            HTTP_X_FORWARDED_PROTO='https',
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('Location', response)

    def test_http_first_forwarded_proto_value_triggers_redirect(self):
        response = self.client.get('/contact/', HTTP_X_FORWARDED_PROTO='http,https')
        self.assertEqual(response.status_code, 301)


@override_settings(SECURE_SSL_REDIRECT=False, STORAGES={
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
})
class MaintenanceTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_enabled_by_default_for_anonymous_visitors(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Something great is coming.')
        self.assertContains(response, 'WEBSITE UNDER DEVELOPMENT')
        self.assertContains(response, 'building a new digital experience to bring innovative technology solutions closer to you.')
        self.assertContains(response, 'href="mailto:hi@bravetech.rw"')
        self.assertContains(response, 'href="tel:+250788769140"')
        self.assertContains(response, 'circuit-art')
        self.assertEqual(response['Cache-Control'], 'private, no-store, max-age=0')
        self.assertIn('Cookie', response['Vary'])

    def test_unfinished_pages_and_posts_are_hidden(self):
        self.assertContains(self.client.get('/thanks/'), 'Something great is coming.')
        data = {'name': 'Example', 'email': 'client@example.com', 'service': 'web', 'message': 'Hello'}
        self.client.post('/inquire/', data)
        self.assertEqual(Inquiry.objects.count(), 0)

    def test_disabled_restores_routes_without_restart(self):
        site = WebsiteSettings.current()
        site.maintenance_mode_enabled = False
        site.save()
        self.assertContains(self.client.get('/'), 'Building what')

    def test_superuser_bypass_and_admin_login(self):
        user = get_user_model().objects.create_superuser('admin', 'admin@example.com', 'strong-password-123')
        self.assertEqual(self.client.get('/admin/login/').status_code, 200)
        self.client.force_login(user)
        self.assertContains(self.client.get('/'), 'Building what')
        self.assertEqual(self.client.get('/admin/').status_code, 200)

    def test_health_accessible(self):
        self.assertEqual(self.client.get('/healthz/').content, b'ok')

    def test_temporary_maintenance_uses_503(self):
        site = WebsiteSettings.current()
        site.maintenance_response_mode = WebsiteSettings.ResponseMode.TEMPORARY
        site.save()
        response = self.client.get('/')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response['Retry-After'], '3600')
        self.assertEqual(response['X-Robots-Tag'], 'noindex, nofollow')

    def test_settings_persist_and_cache_invalidates(self):
        original = WebsiteSettings.current()
        original.maintenance_heading = 'A new page is coming.'
        original.save()
        self.assertEqual(WebsiteSettings.current().maintenance_heading, 'A new page is coming.')
        self.assertContains(self.client.get('/'), 'A new page is coming.')
        self.assertEqual(WebsiteSettings.objects.count(), 1)

    def test_only_configured_official_social_links_render(self):
        site = WebsiteSettings.current()
        self.assertNotContains(self.client.get('/'), 'aria-label="Social media"')
        site.social_github = 'https://github.com/bravetech'
        site.save()
        self.assertContains(self.client.get('/'), 'https://github.com/bravetech')
        site.social_github = 'https://example.com/bravetech'
        with self.assertRaises(ValidationError):
            site.full_clean()
        site.save()
        self.assertNotContains(self.client.get('/'), 'https://example.com/bravetech')

    @override_settings(FORCE_MAINTENANCE_MODE=True)
    def test_emergency_override(self):
        site = WebsiteSettings.current()
        site.maintenance_mode_enabled = False
        site.save()
        self.assertContains(self.client.get('/'), 'Something great is coming.')


@override_settings(SECURE_SSL_REDIRECT=False, EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
                   DEFAULT_FROM_EMAIL='BraveTech Website <hi@bravetech.rw>', CONTACT_RECIPIENT_EMAIL='hi@bravetech.rw',
                   TURNSTILE_SITE_KEY='', TURNSTILE_SECRET_KEY='', CONTACT_RATE_LIMIT_COUNT=3)
class ContactTests(TestCase):
    def setUp(self):
        cache.clear()
        self.data = {'name': 'Example Visitor', 'email': 'visitor@example.com', 'phone': '+250 700 000 000',
                     'subject': 'website', 'message': 'Please help us build a new website.'}

    def test_modal_and_success_under_maintenance(self):
        modal = self.client.get('/contact/')
        self.assertContains(modal, "Let's connect.")
        self.assertContains(modal, 'Great ideas start with a conversation.')
        self.assertContains(modal, 'Full name')
        self.assertIn('no-store', modal['Cache-Control'])
        response = self.client.post('/contact/submit/', self.data, HTTP_HX_REQUEST='true')
        self.assertIn('no-store', response['Cache-Control'])
        self.assertContains(response, 'Thank you for reaching out!')
        inquiry = Inquiry.objects.get()
        self.assertEqual(inquiry.delivery_status, Inquiry.DeliveryStatus.SENT)
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(mail.outbox[0].to, ['hi@bravetech.rw'])
        self.assertEqual(mail.outbox[0].reply_to, ['visitor@example.com'])
        self.assertIn('BT-', mail.outbox[0].body)
        self.assertEqual(mail.outbox[1].to, ['visitor@example.com'])
        self.assertEqual(mail.outbox[1].reply_to, ['hi@bravetech.rw'])
        self.assertIn('We have received your message', mail.outbox[1].body)
        self.assertIn('BT-', mail.outbox[1].subject)

    def test_invalid_and_honeypot(self):
        invalid = {**self.data, 'email': 'not-an-email'}
        response = self.client.post('/contact/submit/', invalid, HTTP_HX_REQUEST='true')
        self.assertContains(response, 'Enter a valid email address')
        self.assertIn('no-store', response['Cache-Control'])
        spam = {**self.data, 'website': 'spam.example'}
        self.client.post('/contact/submit/', spam)
        self.assertEqual(Inquiry.objects.count(), 0)

    def test_smtp_failure_is_saved_and_not_reported_as_success(self):
        with patch('website.contact_mail.EmailMultiAlternatives.send', side_effect=OSError('SMTP unavailable')):
            response = self.client.post('/contact/submit/', self.data)
        self.assertContains(response, 'Email delivery could not be confirmed')
        self.assertNotContains(response, 'successfully sent')
        self.assertEqual(Inquiry.objects.get().delivery_status, Inquiry.DeliveryStatus.FAILED)
        self.assertEqual(len(mail.outbox), 0)

    def test_confirmation_failure_does_not_mark_company_delivery_failed(self):
        with patch('website.contact_mail.EmailMultiAlternatives.send', side_effect=[1, OSError('SMTP unavailable')]):
            response = self.client.post('/contact/submit/', self.data)
        self.assertContains(response, 'Thank you for reaching out!')
        inquiry = Inquiry.objects.get()
        self.assertEqual(inquiry.delivery_status, Inquiry.DeliveryStatus.SENT)
        self.assertIsNotNone(inquiry.delivered_at)

    def test_duplicate_and_rate_limit(self):
        self.client.post('/contact/submit/', self.data)
        self.assertContains(self.client.post('/contact/submit/', self.data), 'already submitted')
        self.assertEqual(Inquiry.objects.count(), 1)
        for i in range(2):
            self.client.post('/contact/submit/', {**self.data, 'message': f'Another distinct message number {i}.'})
        self.assertContains(self.client.post('/contact/submit/', {**self.data, 'message': 'A fourth distinct message.'}), 'Too many messages')
        self.assertEqual(Inquiry.objects.count(), 3)

    def test_csrf_required(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post('/contact/submit/', self.data).status_code, 403)

    @override_settings(TURNSTILE_SITE_KEY='site-key', TURNSTILE_SECRET_KEY='secret-key')
    def test_turnstile_required_when_configured(self):
        self.assertContains(self.client.post('/contact/submit/', self.data), 'Please complete the security check')
        self.assertEqual(Inquiry.objects.count(), 0)


@override_settings(CACHES={
    'default': {
        'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
        'LOCATION': 'website_cache',
    },
})
class SharedWebsiteSettingsCacheTests(TransactionTestCase):
    def test_committed_settings_change_invalidates_other_worker_cache(self):
        site = WebsiteSettings.current()
        other_worker_cache = DatabaseCache('website_cache', {})
        self.assertEqual(other_worker_cache.get(SETTINGS_CACHE_KEY).pk, site.pk)

        site.maintenance_heading = 'Updated maintenance message.'
        with transaction.atomic():
            site.save()

        self.assertIsNone(other_worker_cache.get(SETTINGS_CACHE_KEY))
        self.assertEqual(WebsiteSettings.current().maintenance_heading, 'Updated maintenance message.')
