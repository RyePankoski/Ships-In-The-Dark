"""Where the game's files live, from source or from the PyInstaller bundle."""
import logging
import sys
from pathlib import Path


def setup_logging():
    log_dir = config_dir() / "logs"
    log_dir.mkdir(exist_ok=True)
    logging.basicConfig(
        filename=log_dir / "game.log",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

def asset_dir():
    """The assets folder: beside the source, or inside the frozen build."""
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "assets"
    return Path(__file__).resolve().parent.parent / "assets"

def config_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent
