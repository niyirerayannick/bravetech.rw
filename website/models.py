from django.db import models, transaction
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from urllib.parse import urlsplit

SETTINGS_CACHE_KEY = 'website-settings-v1'

class WebsiteSettings(models.Model):
    class ResponseMode(models.TextChoices):
        PRELAUNCH = 'prelaunch', 'Pre-launch (HTTP 200)'
        TEMPORARY = 'temporary', 'Temporary maintenance (HTTP 503)'

    company_name = models.CharField(max_length=160, default='Bravetech Company Ltd')
    company_logo = models.FileField(upload_to='website/', blank=True, validators=[FileExtensionValidator(['png', 'jpg', 'jpeg', 'webp'])])
    favicon = models.FileField(upload_to='website/', blank=True, validators=[FileExtensionValidator(['png', 'ico', 'webp'])])
    tagline = models.CharField(max_length=160, default='Infinity Possibilities')
    general_email = models.EmailField(default='hi@bravetech.rw')
    sales_email = models.EmailField(default='sales@bravetech.rw')
    phone_number = models.CharField(max_length=40, default='+250 788 769 140')
    physical_address = models.CharField(max_length=255, default='Kigali, Rwanda')
    maintenance_mode_enabled = models.BooleanField(default=True)
    maintenance_response_mode = models.CharField(max_length=12, choices=ResponseMode.choices, default=ResponseMode.PRELAUNCH)
    maintenance_heading = models.CharField(max_length=180, default='Something great is coming.')
    maintenance_description = models.TextField(default="We're building a new digital experience to bring innovative technology solutions closer to you.")
    social_facebook = models.URLField(blank=True)
    social_instagram = models.URLField(blank=True)
    social_linkedin = models.URLField(blank=True)
    social_github = models.URLField(blank=True)
    social_x = models.URLField(blank=True)
    seo_title = models.CharField(max_length=180, default='BraveTech — Infinity Possibilities')
    seo_description = models.CharField(max_length=300, default='Bravetech Company Ltd is building a new digital experience. Technology solutions in Kigali, Rwanda.')
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Website settings'
        verbose_name_plural = 'Website settings'

    def save(self, *args, **kwargs):
        if self.pk and self.pk != 1:
            raise ValidationError('Only one website settings record is allowed.')
        self.pk = 1
        super().save(*args, **kwargs)
        cache.delete(SETTINGS_CACHE_KEY)
        transaction.on_commit(lambda: cache.delete(SETTINGS_CACHE_KEY))

    def delete(self, *args, **kwargs):
        raise ValidationError('Website settings cannot be deleted.')

    @classmethod
    def current(cls):
        obj = cache.get(SETTINGS_CACHE_KEY)
        if obj is None:
            obj, _ = cls.objects.get_or_create(pk=1)
            cache.set(SETTINGS_CACHE_KEY, obj, timeout=300)
        return obj

    def __str__(self):
        return self.company_name

    def clean(self):
        super().clean()
        hosts = {
            'social_linkedin': {'linkedin.com', 'www.linkedin.com'},
            'social_facebook': {'facebook.com', 'www.facebook.com'},
            'social_instagram': {'instagram.com', 'www.instagram.com'},
            'social_github': {'github.com', 'www.github.com'},
        }
        errors = {}
        for field, allowed_hosts in hosts.items():
            url = getattr(self, field)
            if url:
                parsed = urlsplit(url)
                if parsed.scheme != 'https' or parsed.hostname not in allowed_hosts or not parsed.path.strip('/'):
                    errors[field] = 'Enter an official HTTPS profile URL for this platform.'
        if errors:
            raise ValidationError(errors)

    @property
    def official_social_links(self):
        platforms = (
            ('LinkedIn', self.social_linkedin, {'linkedin.com', 'www.linkedin.com'}),
            ('Facebook', self.social_facebook, {'facebook.com', 'www.facebook.com'}),
            ('Instagram', self.social_instagram, {'instagram.com', 'www.instagram.com'}),
            ('GitHub', self.social_github, {'github.com', 'www.github.com'}),
        )
        links = []
        for name, url, hosts in platforms:
            parsed = urlsplit(url)
            if parsed.scheme == 'https' and parsed.hostname in hosts and parsed.path.strip('/'):
                links.append({'name': name, 'url': url})
        return links

class WebsiteCacheEntry(models.Model):
    cache_key = models.CharField(max_length=255, primary_key=True)
    value = models.TextField()
    expires = models.DateTimeField(db_index=True)

    class Meta:
        db_table = 'website_cache'
class Inquiry(models.Model):
    class Subject(models.TextChoices):
        GENERAL = 'general', 'General inquiry'
        WEBSITE = 'website', 'Website development'
        SOFTWARE = 'software', 'Software development'
        DOMAIN = 'domain', 'Domain registration'
        HOSTING = 'hosting', 'Web hosting'
        TECHNICAL = 'technical', 'Technical support'
        PARTNERSHIP = 'partnership', 'Business partnership'
        OTHER = 'other', 'Other'

    class DeliveryStatus(models.TextChoices):
        PENDING = 'pending', 'Pending'
        SENT = 'sent', 'Sent'
        FAILED = 'failed', 'Failed'

    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=40, blank=True)
    subject = models.CharField(max_length=20, choices=Subject.choices, default=Subject.GENERAL)
    service = models.CharField(max_length=30, blank=True, default='', choices=[('web','Web & software development'),('domains','Domains & hosting'),('support','IT support'),('other','Other inquiry')])
    message = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)
    delivery_status = models.CharField(max_length=10, choices=DeliveryStatus.choices, default=DeliveryStatus.PENDING)
    delivered_at = models.DateTimeField(null=True, blank=True)
    reviewed = models.BooleanField(default=False)
    class Meta:
        ordering = ['-created_at']
    def __str__(self): return f'{self.name} — {self.service}'
