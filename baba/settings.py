"""
Django settings for iyou_baba project.
Sovereign sticker vault, discovery index, curation desk, and headless pack API.
"""

from pathlib import Path

import environ

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DEBUG=(bool, True),
    SECRET_KEY=(str, "baba-insecure-dev-secret-key-change-in-production-mesh-vault-001"),
    ALLOWED_HOSTS=(list, ["baba.iyou.me", "127.0.0.1", "localhost", "testserver"]),
    BLOSSOM_CDN_URL=(str, "https://cdn.iyou.me"),
    JOLLY_BABA_DID=(str, "did:key:z6Mkjollybabacanonicalcuratorrootkey0001"),
    ADMIN_DID=(str, "did:key:z6Mkjollybabacanonicalcuratorrootkey0001"),
    CURATOR_DIDS=(list, ["did:key:z6Mkjollybabacanonicalcuratorrootkey0001"]),
    OIDC_RP_CLIENT_ID=(str, "iyou-baba-satellite-client"),
    OIDC_RP_SCOPES=(str, "openid profile email"),
    IDP_AUTH_URL=(str, "https://iyou.me/openid/authorize/"),
    IDP_TOKEN_URL=(str, "https://iyou.me/openid/token/"),
    IDP_USERINFO_URL=(str, "https://iyou.me/openid/userinfo/"),
)

# Read .env file if present
environ.Env.read_env(BASE_DIR / ".env")

# Security settings
SECRET_KEY = env("BABA_SECRET_KEY", default=env("SECRET_KEY"))
DEBUG = env.bool("BABA_DEBUG", default=env.bool("DEBUG", default=True))
ALLOWED_HOSTS = env.list("BABA_ALLOWED_HOSTS", default=env.list("ALLOWED_HOSTS", default=["baba.iyou.me", "127.0.0.1", "localhost", "testserver"]))

# Application definition
INSTALLED_APPS = [
    "whitenoise.runserver_nostatic",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Local Apps
    "apps.core",
    "apps.stickers",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "apps.core.middleware.CorsAndPnaMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "baba.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context.baba_context_processor",
            ],
        },
    },
]

WSGI_APPLICATION = "baba.wsgi.application"
ASGI_APPLICATION = "baba.asgi.application"

# Database
# https://docs.djangoproject.com/en/5.1/ref/settings/#databases
DATA_DIR = Path("/app/data") if Path("/app/data").exists() else BASE_DIR
default_db_path = str(DATA_DIR / "db.sqlite3")
DATABASES = {
    "default": env.db("DATABASE_URL", default=f"sqlite:///{default_db_path}")
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# Authentication backends
AUTHENTICATION_BACKENDS = [
    "apps.core.auth_pkce.PKCEAuthenticationBackend",
    "django.contrib.auth.backends.ModelBackend",
]

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}
WHITENOISE_MANIFEST_STRICT = False

# Cookie Namespace Isolation (Architectural Invariant #4)
SESSION_COOKIE_NAME = env("SESSION_COOKIE_NAME", default="baba_sessionid")
CSRF_COOKIE_NAME = env("CSRF_COOKIE_NAME", default="baba_csrftoken")

# Auth Navigation URLs
LOGIN_URL = "/oidc/init/"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/"

# Sovereign Curators & Jolly Baba Authority Pattern
BLOSSOM_CDN_URL = env("BLOSSOM_CDN_URL")
JOLLY_BABA_DID = env("JOLLY_BABA_DID")
ADMIN_DID = env("ADMIN_DID", default=JOLLY_BABA_DID)
CURATOR_DIDS = env.list("CURATOR_DIDS", default=[JOLLY_BABA_DID])

# Required in ALL satellites behind reverse proxy (Rule 1)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True

# OIDC RP Configuration (Secretless PKCE)
OIDC_BASE_URL = env("OIDC_BASE_URL", default="https://iyou.me").rstrip("/")
OIDC_RP_CLIENT_ID = env("OIDC_RP_CLIENT_ID", default="iyou-baba-satellite-client")
OIDC_RP_SCOPES = env("OIDC_RP_SCOPES", default="openid profile email")
OIDC_AUTHENTICATION_CALLBACK_URL = "oidc_authentication_callback"
IDP_AUTH_URL = env("IDP_AUTH_URL", default=f"{OIDC_BASE_URL}/openid/authorize/")
IDP_TOKEN_URL = env("IDP_TOKEN_URL", default=f"{OIDC_BASE_URL}/openid/token/")
IDP_USERINFO_URL = env("IDP_USERINFO_URL", default=f"{OIDC_BASE_URL}/openid/userinfo/")

# Default primary key field type
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
