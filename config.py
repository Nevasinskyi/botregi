from pathlib import Path

COMMAND_PATTERNS = [
    r'^\.startrp(?:\s+.*)?$',
    r'^\.unrp(?:\s+.*)?$',
    r'^\.list$',
    r'^\.clearrp$',
    r'^\.chatid$',
    r'^\.pickmeon$',
    r'^\.pickmeoff$',
    r'^\.photo(?:\s+.*)?$',
    r'^\.menu$',
    r'^\.id$',
]
BASE_DIR = Path(__file__).resolve().parent
PHRASES_FILE = BASE_DIR / "phrases.txt"
PHOTOS_DIR = BASE_DIR / "photos"

