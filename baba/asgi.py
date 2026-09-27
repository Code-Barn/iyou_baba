"""
ASGI config for iyou_baba project.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "baba.settings")
application = get_asgi_application()
