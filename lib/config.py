import configparser
import os
from pathlib import Path

# Settings are read from the environment first, then from config.ini
# (located next to the project, or at the path given in BOT_CONFIG).
CONFIG_PATH = Path(
    os.environ.get("BOT_CONFIG", Path(__file__).resolve().parent.parent / "config.ini")
)

_config = configparser.ConfigParser()
_config.read(CONFIG_PATH)

DOCS_VERSION = "3.10"
DOCS_URL = f"https://python-docs-es.readthedocs.io/es/{DOCS_VERSION}"


def get_setting(key, env=None):
    """Return a setting from the environment variable `env` or config.ini."""
    if env and os.environ.get(env):
        return os.environ[env]
    return _config["DEFAULT"].get(key)
