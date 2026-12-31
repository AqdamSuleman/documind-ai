"""Run the DocuMind AI startup check with python -m documind."""

import logging
import sys

from .config import load_settings
from .exceptions import ConfigurationError

logger = logging.getLogger("documind")


def main() -> int:
    try:
        settings = load_settings()
    except ConfigurationError as exc:
        print(exc, file=sys.stderr)
        return 2

    logging.basicConfig(
        level=settings.log_level,
        format="%(levelname)s %(name)s %(message)s",
    )
    logger.debug("Loaded settings for %s", settings.environment)
    print("DocuMind AI | Startup check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
