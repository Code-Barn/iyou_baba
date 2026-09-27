"""
WSGI config for iyou_baba project.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "baba.settings")
application = get_wsgi_application()
