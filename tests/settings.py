SECRET_KEY = "tests"
DEBUG = False
ALLOWED_HOSTS = ["testserver"]
ROOT_URLCONF = "tests.urls"
USE_I18N = True
LANGUAGE_CODE = "en"
LANGUAGES = [("en", "English"), ("de", "German")]
INSTALLED_APPS = ["django.contrib.contenttypes", "django.contrib.auth", "django_llmstxt"]
MIDDLEWARE = [
    "django.middleware.locale.LocaleMiddleware",
    "django_llmstxt.middleware.LlmsTxtMiddleware",
    "django.middleware.common.CommonMiddleware",
]
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": ["tests/templates"],
    "OPTIONS": {"context_processors": ["django.template.context_processors.request"]},
}]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
LLMSTXT = {
    "SITE_URL": "https://example.test",
    "MARKDOWN_PAGES": {"about", "secret", "docs_page"},
    "SCOPES": ["/", "/docs/"],
    "DROP_SELECTORS": [".breadcrumbs"],
    "DROP_LINKS": ["/checkout/"],
}
