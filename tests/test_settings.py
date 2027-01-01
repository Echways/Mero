import os

os.environ.setdefault("SECRET_KEY", "tests-only")
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("ENV_FILE", "")
os.environ.setdefault("DJANGO_ENV", "dev")

from TimeTicket.settings import *  # noqa: E402,F403
