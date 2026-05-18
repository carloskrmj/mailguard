import logging


def setup_logging(level: str = "INFO", debug: bool = False) -> None:
    resolved_level = "DEBUG" if debug else level.upper()
    logging.basicConfig(
        level=getattr(logging, resolved_level, logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
