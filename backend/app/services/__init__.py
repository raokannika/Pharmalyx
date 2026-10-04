"""
Services package
"""
from pathlib import Path

_services_dir = Path(__file__).resolve().parent.parent.parent / "services"
if str(_services_dir) not in __path__:
    __path__.append(str(_services_dir))
