import os
import environ
from config.settings.base import *

env = environ.Env(
    DEBUG=(bool, True),
)

# Reading .env file
environ.Env.read_env(os.path.join(BASE_DIR.parent, '.env'))

SECRET_KEY = env('SECRET_KEY', default='django-insecure-m3&$gz-5@q(#g6bnrh_*qz#10g#077c&kccj!v5=kt-iux&d9c')
DEBUG = env('DEBUG')

ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=['*'])

INSTALLED_APPS += [
    'rest_framework',
    'drf_spectacular',
    'apps.messages_scraper',
]

REST_FRAMEWORK = {
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}

SPECTACULAR_SETTINGS = {
    'TITLE': 'WMB Message Scraper API',
    'DESCRIPTION': 'API for scraping and exporting pregações',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
}

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR.parent / 'messages.db',
    }
}
