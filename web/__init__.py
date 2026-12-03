"""PunkGram local web UI (lab-only, bind 127.0.0.1 by default)."""

__all__ = ["create_app"]


def create_app():
    from web.app import create_app as _create

    return _create()
