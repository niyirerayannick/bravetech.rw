import json
import os
import subprocess
import sys
from pathlib import Path

from django.test import SimpleTestCase


BASE_DIR = Path(__file__).resolve().parent.parent


def settings_environment(**overrides):
    env = os.environ.copy()
    for name in (
        'DATABASE_URL',
        'DB_ENGINE',
        'POSTGRES_DB',
        'POSTGRES_USER',
        'POSTGRES_PASSWORD',
        'POSTGRES_HOST',
        'POSTGRES_PORT',
        'DJANGO_DEBUG',
        'DJANGO_SECRET_KEY',
        'DJANGO_SECURE_SSL_REDIRECT',
        'TRUST_HTTPS_PROXY',
    ):
        env.pop(name, None)
    env.update({
        'DJANGO_DEBUG': '0',
        'DJANGO_SECRET_KEY': 'test-secret-key',
        'DJANGO_SETTINGS_MODULE': 'config.settings',
        'PYTHONPATH': str(BASE_DIR),
        'PYTHON_DOTENV_DISABLED': '1',
        **overrides,
    })
    return env


class DatabaseConfigurationTests(SimpleTestCase):
    def test_production_defaults_to_https_and_trusted_proxy(self):
        result = subprocess.run(
            [
                sys.executable,
                '-c',
                'import json; from django.conf import settings; '
                'print(json.dumps({'
                '"debug": settings.DEBUG, '
                '"redirect": settings.SECURE_SSL_REDIRECT, '
                '"proxy_header": settings.SECURE_PROXY_SSL_HEADER, '
                '"session_cookie": settings.SESSION_COOKIE_SECURE, '
                '"csrf_cookie": settings.CSRF_COOKIE_SECURE'
                '}))',
            ],
            cwd=BASE_DIR,
            env=settings_environment(
                DATABASE_URL='postgresql://url_user:url_pass@coolify-db:5432/url_db',
            ),
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        settings = json.loads(result.stdout)
        self.assertFalse(settings['debug'])
        self.assertTrue(settings['redirect'])
        self.assertEqual(settings['proxy_header'], ['HTTP_X_FORWARDED_PROTO', 'https'])
        self.assertTrue(settings['session_cookie'])
        self.assertTrue(settings['csrf_cookie'])

    def test_production_rejects_https_redirect_without_trusted_proxy(self):
        result = subprocess.run(
            [sys.executable, '-c', 'import config.settings'],
            cwd=BASE_DIR,
            env=settings_environment(
                DATABASE_URL='postgresql://url_user:url_pass@coolify-db:5432/url_db',
                DJANGO_SECURE_SSL_REDIRECT='1',
                TRUST_HTTPS_PROXY='0',
            ),
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn('TRUST_HTTPS_PROXY must be enabled', result.stderr)

    def test_https_redirect_environment_override_keeps_secure_cookies(self):
        result = subprocess.run(
            [
                sys.executable,
                '-c',
                'import json; from django.conf import settings; '
                'print(json.dumps({'
                '"redirect": settings.SECURE_SSL_REDIRECT, '
                '"session_cookie": settings.SESSION_COOKIE_SECURE, '
                '"csrf_cookie": settings.CSRF_COOKIE_SECURE'
                '}))',
            ],
            cwd=BASE_DIR,
            env=settings_environment(
                DATABASE_URL='postgresql://url_user:url_pass@coolify-db:5432/url_db',
                DJANGO_SECURE_SSL_REDIRECT='0',
                TRUST_HTTPS_PROXY='1',
            ),
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        settings = json.loads(result.stdout)
        self.assertFalse(settings['redirect'])
        self.assertTrue(settings['session_cookie'])
        self.assertTrue(settings['csrf_cookie'])

    def test_database_url_takes_precedence_over_postgres_variables(self):
        result = subprocess.run(
            [
                sys.executable,
                '-c',
                'import json; from django.conf import settings; '
                'print(json.dumps(settings.DATABASES["default"]))',
            ],
            cwd=BASE_DIR,
            env=settings_environment(
                DATABASE_URL='postgresql://url_user:url_pass@coolify-db:5432/url_db',
                POSTGRES_DB='other_db',
                POSTGRES_USER='other_user',
                POSTGRES_PASSWORD='other_pass',
                POSTGRES_HOST='db',
                POSTGRES_PORT='5433',
            ),
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        database = json.loads(result.stdout)
        self.assertEqual(database['NAME'], 'url_db')
        self.assertEqual(database['USER'], 'url_user')
        self.assertEqual(database['PASSWORD'], 'url_pass')
        self.assertEqual(database['HOST'], 'coolify-db')
        self.assertEqual(database['PORT'], '5432')

    def test_production_requires_database_url_even_with_postgres_variables(self):
        result = subprocess.run(
            [sys.executable, '-c', 'import config.settings'],
            cwd=BASE_DIR,
            env=settings_environment(
                DATABASE_URL='',
                POSTGRES_DB='bravetech',
                POSTGRES_USER='bravetech',
                POSTGRES_PASSWORD='local-only',
                POSTGRES_HOST='db',
                POSTGRES_PORT='5432',
            ),
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn('DATABASE_URL is required in production', result.stderr)

    def test_production_rejects_local_compose_hostname_in_database_url(self):
        result = subprocess.run(
            [sys.executable, '-c', 'import config.settings'],
            cwd=BASE_DIR,
            env=settings_environment(
                DATABASE_URL='postgresql://url_user:url_pass@db:5432/bravetech',
            ),
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(
            'DATABASE_URL must use the Coolify PostgreSQL internal hostname',
            result.stderr,
        )
