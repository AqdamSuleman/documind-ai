"""Run the DocuMind AI startup check with python -m documind."""

import sys

from .config import configure_logging, load_settings
from .exceptions import ConfigurationError


def main() -> int:
    try:
        settings = load_settings()
    except ConfigurationError as exc:
        print(exc, file=sys.stderr)
        return 2

    configure_logging(settings)
    print("DocuMind AI | Startup check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
