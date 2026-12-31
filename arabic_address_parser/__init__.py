"""تحليل العناوين العربية إلى حقول منفصلة."""

from .dictionary import CITIES, DISTRICTS, GOVERNORATES
from .normalize import clean, normalize_for_match, to_ascii_digits
from .parser import address_key, format_address, parse_address

__version__ = "1.0.0"
__all__ = [
    "CITIES",
    "DISTRICTS",
    "GOVERNORATES",
    "address_key",
    "clean",
    "format_address",
    "normalize_for_match",
    "parse_address",
    "to_ascii_digits",
]
