"""
Django settings for data_storage_app project.

Environment Configuration:
- .env file is loaded automatically on startup
- All settings support environment variables with sensible defaults
- See .env.example for all available configuration options
"""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
LOCAL_DATA_DIR = BASE_DIR / '.local_data'
LOCAL_DATA_DIR.mkdir(parents=True, exist_ok=True)

# Load environment variables from .env file
# This allows configuration without modifying code
env_file = BASE_DIR / '.env'
if env_file.exists():
    load_dotenv(env_file)
    print(f"✓ Loaded environment from {env_file}")
else:
    print(f"⚠ No .env file found at {env_file}")
    print("  Using environment variables or defaults")

# ============================================================================
# CORE DJANGO SETTINGS
# ============================================================================

SECRET_KEY = os.getenv('DJANGO_SECRET_KEY', 'dev-key-for-local-testing-only')

DEBUG = os.getenv('DEBUG', 'True') == 'True'

# ALLOWED_HOSTS: configurable via env var, with Docker-friendly defaults.
# Accepts comma-separated list; wildcards like .ngrok-free.app are supported.
_default_hosts = 'localhost,127.0.0.1,0.0.0.0,django'
_allowed_hosts_env = os.getenv('ALLOWED_HOSTS', _default_hosts)
ALLOWED_HOSTS = [h.strip() for h in _allowed_hosts_env.split(',') if h.strip()]
# Always ensure ngrok wildcard domains are allowed (all known ngrok suffixes)
for _ngrok_domain in ['.ngrok-free.app', '.ngrok-free.dev', '.ngrok.io', '.ngrok.app', '.ngrok.dev']:
    if _ngrok_domain not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(_ngrok_domain)


# ============================================================================
# INSTALLED APPS & MIDDLEWARE
# ============================================================================

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'corsheaders',  # Cross-Origin Resource Sharing for frontend
    'rest_framework',  # Django REST Framework
    'core',  # Our core application
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',  # CORS handling
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# ============================================================================
# URL ROUTING & TEMPLATES
# ============================================================================

ROOT_URLCONF = 'data_storage_app.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'data_storage_app.wsgi.application'

# ============================================================================
# DATABASE CONFIGURATION
# ============================================================================
# Supports both SQLite (local) and PostgreSQL (Cloud SQL)
# Set USE_CLOUD_SQL=True in .env to use Cloud SQL

if os.getenv('USE_CLOUD_SQL') == 'True':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'HOST': os.getenv('DB_HOST'),
            'USER': os.getenv('DB_USER'),
            'PASSWORD': os.getenv('DB_PASSWORD'),
            'NAME': os.getenv('DB_NAME'),
            'PORT': os.getenv('DB_PORT', '5432'),
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': LOCAL_DATA_DIR / 'db.sqlite3',
        }
    }

# ============================================================================
# AUTHENTICATION & SECURITY
# ============================================================================

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# ============================================================================
# INTERNATIONALIZATION & LOCALIZATION
# ============================================================================

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# ============================================================================
# STATIC & MEDIA FILES
# ============================================================================

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ============================================================================
# GCP CONFIGURATION
# ============================================================================
# Configure these in .env file:
# USE_GCP=True/False
# GCP_PROJECT_IDS=project1,project2
# GCP_PRIMARY_PROJECT=project1

GCP_PROJECT_IDS = os.getenv('GCP_PROJECT_IDS', 'primary-project').split(',')
GCP_PRIMARY_PROJECT = os.getenv('GCP_PRIMARY_PROJECT', 'primary-project')
USE_GCP = os.getenv('USE_GCP', 'False') == 'True'

# ============================================================================
# CLOUD TASKS CONFIGURATION
# ============================================================================

CLOUD_TASKS_QUEUE = os.getenv('CLOUD_TASKS_QUEUE', 'default')
CLOUD_TASKS_LOCATION = os.getenv('CLOUD_TASKS_LOCATION', 'us-central1')

# ============================================================================
# REST FRAMEWORK CONFIGURATION
# ============================================================================

REST_FRAMEWORK = {
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
}

# ============================================================================
# CORS CONFIGURATION
# ============================================================================
# Allow frontend to make requests from these origins
# Add more origins as needed for production

CORS_ALLOWED_ORIGINS = [
    'http://localhost:3000',    # React dev server (primary)
    'http://127.0.0.1:3000',    # React dev server (localhost)
    'http://localhost:3001',    # React dev server (fallback port)
    'http://127.0.0.1:3001',    # React dev server (localhost fallback)
    'http://localhost:8000',    # Django server
    'http://127.0.0.1:8000',    # Django server (localhost)
]

CORS_ALLOW_CREDENTIALS = True

# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================
# Configure logging to display all operations including GCP operations

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
            'datefmt': '%Y-%m-%d %H:%M:%S',
        },
        'simple': {
            'format': '{levelname} {asctime} {message}',
            'style': '{',
            'datefmt': '%Y-%m-%d %H:%M:%S',
        },
        'detailed': {
            'format': '[{asctime}] {levelname} | {name} | {message}',
            'style': '{',
            'datefmt': '%Y-%m-%d %H:%M:%S',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'simple',
            'level': 'DEBUG',
        },
        'console_detailed': {
            'class': 'logging.StreamHandler',
            'formatter': 'detailed',
            'level': 'DEBUG',
        },
        'file': {
            'class': 'logging.FileHandler',
            'filename': os.path.join(BASE_DIR, 'logs', 'django.log'),
            'formatter': 'verbose',
            'level': 'DEBUG',
        },
        'gcp_file': {
            'class': 'logging.FileHandler',
            'filename': os.path.join(BASE_DIR, 'logs', 'gcp_operations.log'),
            'formatter': 'detailed',
            'level': 'DEBUG',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'core': {
            'handlers': ['console_detailed', 'gcp_file'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'core.views': {
            'handlers': ['console_detailed', 'gcp_file'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'core.csv_validator': {
            'handlers': ['console_detailed', 'gcp_file'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'core.gcp_manager': {
            'handlers': ['console_detailed', 'gcp_file'],
            'level': 'DEBUG',
            'propagate': False,
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'DEBUG',
    },
}

# Ensure logs directory exists
LOGS_DIR = os.path.join(BASE_DIR, 'logs')
if not os.path.exists(LOGS_DIR):
    os.makedirs(LOGS_DIR, exist_ok=True)

# ============================================================================
# ENVIRONMENT STATUS
# ============================================================================

print("\n" + "="*70)
print("Django Settings Loaded Successfully!")
print("="*70)
print(f"DEBUG: {DEBUG}")
print(f"DATABASE: {'Cloud SQL (PostgreSQL)' if os.getenv('USE_CLOUD_SQL') == 'True' else 'SQLite'}")
print(f"GCP ENABLED: {USE_GCP}")
print(f"ALLOWED HOSTS: {', '.join(ALLOWED_HOSTS)}")
print("="*70 + "\n")
