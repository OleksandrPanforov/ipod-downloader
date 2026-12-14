import json
import os

APP_DIR_NAME = "iPodDownloader"


def default_dest():
    return os.path.join(os.path.expanduser("~"), "Music")


def config_path(base=None):
    if base is None:
        if os.name == "nt":
            base = os.environ.get("APPDATA") or os.path.expanduser("~")
        else:
            base = os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, APP_DIR_NAME, "config.json")


def load_last_dest(base=None):
    try:
        with open(config_path(base), encoding="utf-8") as fh:
            return json.load(fh).get("last_dest")
    except Exception:
        return None


def save_last_dest(dest, base=None):
    path = config_path(base)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"last_dest": dest}, fh)
