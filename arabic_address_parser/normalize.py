"""توحيد نص العنوان العربي قبل تحليله."""

from __future__ import annotations

import re

ARABIC_INDIC = "٠١٢٣٤٥٦٧٨٩"
EXTENDED_INDIC = "۰۱۲۳۴۵۶۷۸۹"
ASCII_DIGITS = "0123456789"

_DIGITS = str.maketrans(ARABIC_INDIC + EXTENDED_INDIC, ASCII_DIGITS + ASCII_DIGITS)
_DIACRITICS = re.compile(r"[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed]")
_BIDI = re.compile(r"[\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
_SPACES = re.compile(r"[ \t\u00a0\u2000-\u200a\u202f\u205f]+")
_ALEF = re.compile("[إأآٱ]")
_HAMZA_YA = re.compile("[ىئ]")
_TA_MARBUTA = re.compile("ة")

TATWEEL = "\u0640"


def to_ascii_digits(text: str) -> str:
    return str(text).translate(_DIGITS)


def clean(text: str) -> str:
    """شيل التشكيل والكشيدة وعلامات الاتجاه، ووحّد المسافات."""
    value = _BIDI.sub("", str(text))
    value = _DIACRITICS.sub("", value).replace(TATWEEL, "")
    return _SPACES.sub(" ", value).strip()


def normalize_for_match(text: str) -> str:
    """صيغة موحّدة للمقارنة: همزات، ياء، تاء مربوطة، أرقام، حروف صغيرة."""
    value = clean(text)
    value = to_ascii_digits(value)
    value = _ALEF.sub("ا", value)
    value = _HAMZA_YA.sub("ي", value)
    value = _TA_MARBUTA.sub("ه", value)
    return _SPACES.sub(" ", value).strip().lower()


def strip_punctuation(text: str) -> str:
    """شيل الفواصل والنقط من طرفي المقطع."""
    return str(text).strip(" \t.,;:-–—،؛/")


def digits_in(text: str) -> list:
    return re.findall(r"\d+", to_ascii_digits(text))
