import os
from pathlib import Path
from urllib.parse import unquote, urlparse

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env', override=False)


def env_bool(name, default=False):
    return os.getenv(name, str(default)).lower() in ('1', 'true', 'yes')


def env_list(name, default=''):
    return [x.strip() for x in os.getenv(name, default).split(',') if x.strip()]


def database_from_url(url):
    parsed = urlparse(url)
    scheme = parsed.scheme.lower()
    if scheme in ('postgres', 'postgresql'):
        engine = 'django.db.backends.postgresql'
    else:
        raise RuntimeError('DATABASE_URL must use postgres:// or postgresql://.')
    name = unquote(parsed.path.lstrip('/'))
    if not name:
        raise RuntimeError('DATABASE_URL must include a database name.')
    config = {
        'ENGINE': engine,
        'NAME': name,
        'USER': unquote(parsed.username or ''),
        'PASSWORD': unquote(parsed.password or ''),
        'HOST': parsed.hostname or '',
        'PORT': str(parsed.port or ''),
        'CONN_MAX_AGE': int(os.getenv('DB_CONN_MAX_AGE', '60')),
        'CONN_HEALTH_CHECKS': env_bool('DB_CONN_HEALTH_CHECKS', True),
    }
    sslmode = os.getenv('DB_SSLMODE', '')
    if sslmode:
        config['OPTIONS'] = {'sslmode': sslmode}
    return config

DEBUG = env_bool('DJANGO_DEBUG')
SECRET_KEY = os.getenv('DJANGO_SECRET_KEY')
if not SECRET_KEY:
    raise RuntimeError('Set DJANGO_SECRET_KEY in the environment.')
ALLOWED_HOSTS = env_list('DJANGO_ALLOWED_HOSTS', 'bravetech.rw,www.bravetech.rw,localhost,127.0.0.1')
CSRF_TRUSTED_ORIGINS = env_list('DJANGO_CSRF_TRUSTED_ORIGINS', 'https://bravetech.rw,https://www.bravetech.rw')
INSTALLED_APPS = ['django.contrib.admin','django.contrib.auth','django.contrib.contenttypes','django.contrib.sessions','django.contrib.messages','django.contrib.staticfiles','accounts','website']
MIDDLEWARE = ['django.middleware.security.SecurityMiddleware','whitenoise.middleware.WhiteNoiseMiddleware','django.contrib.sessions.middleware.SessionMiddleware','django.middleware.common.CommonMiddleware','django.middleware.csrf.CsrfViewMiddleware','django.contrib.auth.middleware.AuthenticationMiddleware','website.middleware.MaintenanceModeMiddleware','django.contrib.messages.middleware.MessageMiddleware','django.middleware.clickjacking.XFrameOptionsMiddleware']
ROOT_URLCONF = 'config.urls'
TEMPLATES = [{'BACKEND':'django.template.backends.django.DjangoTemplates','DIRS':[BASE_DIR/'templates'],'APP_DIRS':True,'OPTIONS':{'context_processors':['django.template.context_processors.request','django.contrib.auth.context_processors.auth','django.contrib.messages.context_processors.messages']}}]
WSGI_APPLICATION = 'config.wsgi.application'
DATABASE_URL = os.getenv('DATABASE_URL', '').strip()
DB_ENGINE = os.getenv('DB_ENGINE', 'postgres').lower()
if not DEBUG and not DATABASE_URL:
    raise RuntimeError('DATABASE_URL is required in production (DJANGO_DEBUG=0).')
if DATABASE_URL:
    database_config = database_from_url(DATABASE_URL)
    if not DEBUG and database_config['HOST'].lower() == 'db':
        raise RuntimeError(
            "DATABASE_URL must use the Coolify PostgreSQL internal hostname; "
            "'db' is reserved for local Docker Compose."
        )
    DATABASES = {'default': database_config}
elif DB_ENGINE == 'postgres':
    missing = [name for name in ('POSTGRES_DB', 'POSTGRES_USER', 'POSTGRES_PASSWORD', 'POSTGRES_HOST', 'POSTGRES_PORT') if not os.getenv(name)]
    if missing:
        raise RuntimeError('Missing PostgreSQL environment variables: ' + ', '.join(missing))
    config = {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('POSTGRES_DB'),
        'USER': os.getenv('POSTGRES_USER'),
        'PASSWORD': os.getenv('POSTGRES_PASSWORD'),
        'HOST': os.getenv('POSTGRES_HOST'),
        'PORT': os.getenv('POSTGRES_PORT'),
        'CONN_MAX_AGE': int(os.getenv('DB_CONN_MAX_AGE', '60')),
        'CONN_HEALTH_CHECKS': env_bool('DB_CONN_HEALTH_CHECKS', True),
    }
    sslmode = os.getenv('DB_SSLMODE', '')
    if sslmode:
        config['OPTIONS'] = {'sslmode': sslmode}
    DATABASES = {'default': config}
elif DB_ENGINE == 'sqlite':
    if not DEBUG and not env_bool('DJANGO_ALLOW_SQLITE'):
        raise RuntimeError('SQLite is not allowed when DEBUG is off. Use DATABASE_URL or PostgreSQL settings.')
    DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': BASE_DIR / os.getenv('SQLITE_NAME', 'db.sqlite3')}}
else:
    raise RuntimeError('Configure DATABASE_URL, or set DB_ENGINE to postgres or sqlite.')
AUTH_USER_MODEL = 'accounts.User'
AUTH_PASSWORD_VALIDATORS = [{'NAME': 'django.contrib.auth.password_validation.'+v} for v in ['UserAttributeSimilarityValidator','MinimumLengthValidator','CommonPasswordValidator','NumericPasswordValidator']]
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Africa/Kigali'
USE_I18N = True
USE_TZ = True
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR/'static']
STATIC_ROOT = BASE_DIR/'staticfiles'
MEDIA_ROOT = BASE_DIR/'media'
MEDIA_URL = '/media/'
CACHES = {'default': {'BACKEND': 'django.core.cache.backends.db.DatabaseCache', 'LOCATION': 'website_cache'}}
FORCE_MAINTENANCE_MODE = env_bool('FORCE_MAINTENANCE_MODE')
STORAGES = {'default':{'BACKEND':'django.core.files.storage.FileSystemStorage'},'staticfiles':{'BACKEND':'whitenoise.storage.CompressedManifestStaticFilesStorage'}}
WHITENOISE_MAX_AGE = 31536000 if not DEBUG else 0
WHITENOISE_AUTOREFRESH = DEBUG
WHITENOISE_USE_FINDERS = DEBUG
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
TRUST_HTTPS_PROXY = env_bool('TRUST_HTTPS_PROXY', not DEBUG)
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https') if TRUST_HTTPS_PROXY else None
SECURE_SSL_REDIRECT = env_bool('DJANGO_SECURE_SSL_REDIRECT', not DEBUG)
if not DEBUG and SECURE_SSL_REDIRECT and not TRUST_HTTPS_PROXY:
    raise RuntimeError('TRUST_HTTPS_PROXY must be enabled when HTTPS redirects are enabled behind the production proxy.')
SECURE_REDIRECT_EXEMPT = [r'^healthz/$']
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_HSTS_SECONDS = int(os.getenv('DJANGO_HSTS_SECONDS','0'))
X_FRAME_OPTIONS = 'DENY'
COMPANY_ADDRESS = os.getenv('COMPANY_ADDRESS','Kigali, Rwanda')
EMAIL_BACKEND = os.getenv('EMAIL_BACKEND', 'django.core.mail.backends.smtp.EmailBackend')
EMAIL_HOST = os.getenv('EMAIL_HOST', 'smtppro.zoho.com')
EMAIL_PORT = int(os.getenv('EMAIL_PORT', '587'))
EMAIL_USE_TLS = env_bool('EMAIL_USE_TLS', True)
EMAIL_USE_SSL = env_bool('EMAIL_USE_SSL', False)
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', '')
EMAIL_TIMEOUT = int(os.getenv('EMAIL_TIMEOUT', '10'))
DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL', 'BraveTech Website <hi@bravetech.rw>')
CONTACT_RECIPIENT_EMAIL = os.getenv('CONTACT_RECIPIENT_EMAIL', 'hi@bravetech.rw')
CONTACT_RATE_LIMIT_COUNT = int(os.getenv('CONTACT_RATE_LIMIT_COUNT', '3'))
CONTACT_RATE_LIMIT_SECONDS = int(os.getenv('CONTACT_RATE_LIMIT_SECONDS', '3600'))
TURNSTILE_SITE_KEY = os.getenv('TURNSTILE_SITE_KEY', '')
TURNSTILE_SECRET_KEY = os.getenv('TURNSTILE_SECRET_KEY', '')
