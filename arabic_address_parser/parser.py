"""تحليل عنوان عربي حر إلى حقول منفصلة."""

from __future__ import annotations

import re

from .dictionary import (
    APARTMENT_WORDS,
    BUILDING_WORDS,
    CITIES,
    COUNTRY_NAMES,
    DISTRICTS,
    DISTRICT_WORDS,
    FLOOR_WORDS,
    GOVERNORATES,
    ORDINALS,
    STREET_WORDS,
)
from .normalize import clean, digits_in, normalize_for_match, strip_punctuation, to_ascii_digits

_SPLIT = re.compile(r"[،,؛;|\n]+|\s+[-–—]+\s+|[-–—]+")
_POSTAL = re.compile(r"^\d{5}$")
_TRAILING_POSTAL = re.compile(r"^(.*?)\s*(\d{5})$")
_NUMBER_AT_START = re.compile(r"^(\d+)\s*")
_SHORT_STREET = re.compile(r"(^|\s)ش(\s|\.)")

FIELDS = ("street", "street_number", "building", "building_number", "floor",
          "apartment", "district", "city", "governorate", "postal_code", "country")

_ORDINALS_SORTED = sorted(ORDINALS, key=len, reverse=True)


def _ordinal(key: str):
    for word in _ORDINALS_SORTED:
        if word in key:
            return ORDINALS[word]
    return None


def _leading_number(text: str):
    match = _NUMBER_AT_START.match(to_ascii_digits(text))
    return match.group(1) if match else None


def _classify(segment: str, key: str) -> list:
    """أنواع المقطع: قائمة (حقل، قيمة)."""
    value = to_ascii_digits(segment)
    pairs = []

    # «الرياض ١٢٢١١» = مدينة + كود بريدي
    trailing = _TRAILING_POSTAL.match(key)
    if trailing:
        head = trailing.group(1).strip()
        if head in CITIES or head in DISTRICTS or head in GOVERNORATES:
            pairs.append(("postal_code", trailing.group(2)))
            value = to_ascii_digits(segment)[: -5].strip(" ،,-")
            key = head

    if _POSTAL.match(key.replace(" ", "")):
        return [("postal_code", digits_in(key)[0])]

    if any(word in key for word in FLOOR_WORDS):
        numbers = digits_in(key)
        if numbers:
            pairs.append(("floor", numbers[0]))
            return pairs
        ordinal = _ordinal(key)
        if ordinal is not None:
            pairs.append(("floor", str(ordinal)))
            return pairs

    if any(word in key for word in APARTMENT_WORDS):
        numbers = digits_in(key)
        if numbers:
            pairs.append(("apartment", numbers[0]))
            return pairs

    if any(word in key for word in BUILDING_WORDS):
        pairs.append(("building", value))
        return pairs

    if any(word in key for word in STREET_WORDS) or _SHORT_STREET.search(key):
        pairs.append(("street", value))
        return pairs

    if any(key.startswith(word) or f" {word}" in key for word in DISTRICT_WORDS):
        pairs.append(("district", value))
        return pairs

    if key in DISTRICTS:
        pairs.append(("district", value))
        return pairs

    if key in CITIES:
        pairs.append(("city", value))
        return pairs

    if key in GOVERNORATES:
        pairs.append(("governorate", value))
        return pairs

    return pairs


def parse_address(text: str) -> dict:
    """عنوان واحد ← حقول + مفتاح موحّد + اللي ناقص."""
    result = {field: None for field in FIELDS}
    extra = []
    inferred = []

    raw_segments = [strip_punctuation(part) for part in _SPLIT.split(clean(text or ""))]
    segments = [segment for segment in raw_segments if segment]

    city_index = None
    for index, segment in enumerate(segments):
        key = normalize_for_match(segment)
        pairs = _classify(segment, key)

        for field, value in pairs:
            if field == "street":
                numbers = digits_in(value)
                if numbers:
                    result["street_number"] = numbers[0] if _leading_number(value) else numbers[-1]
                result["street"] = value
            elif field == "building":
                result["building"] = value
                rest = re.sub(r"^\S+\s*", "", value)
                number = _leading_number(rest)
                if number:
                    result["building_number"] = number
            elif field == "city":
                if result["city"]:
                    if not result["governorate"]:
                        result["governorate"] = value
                    continue
                result["city"] = value
                city_index = index
            elif field == "governorate":
                if not result["governorate"]:
                    result["governorate"] = value
            else:
                if not result[field]:
                    result[field] = value

        if not pairs:
            extra.append(segment)

    # استنتاج موضعي: مقطع مش معروف قبل المدينة = الحي
    if not result["district"] and extra:
        before_city = [segment for i, segment in enumerate(segments)
                       if segment in extra and (city_index is None or i < city_index)]
        if before_city:
            result["district"] = to_ascii_digits(before_city[-1])
            extra.remove(before_city[-1])
            inferred.append("district")

    # المدينة من الحي المعروف، أو من المحافظة
    if not result["city"]:
        district_key = normalize_for_match(result["district"] or "")
        if district_key in DISTRICTS:
            result["city"] = DISTRICTS[district_key][0]
            inferred.append("city")
        elif result["governorate"]:
            result["city"] = result["governorate"]
            inferred.append("city")

    # المحافظة والدولة من المدينة
    city_key = normalize_for_match(result["city"] or "")
    if city_key in CITIES:
        governorate, country = CITIES[city_key]
        if not result["governorate"]:
            result["governorate"] = governorate
            inferred.append("governorate")
        result["country"] = country
    else:
        district_key = normalize_for_match(result["district"] or "")
        if district_key in DISTRICTS:
            _city, district_governorate, district_country = DISTRICTS[district_key]
            if not result["governorate"]:
                result["governorate"] = district_governorate
                inferred.append("governorate")
            result["country"] = district_country
        elif result["governorate"]:
            result["country"] = GOVERNORATES.get(normalize_for_match(result["governorate"]))

    result["country_name"] = COUNTRY_NAMES.get(result["country"]) if result["country"] else None
    result["extra"] = [to_ascii_digits(item) for item in extra]
    result["inferred"] = inferred
    result["missing"] = [field for field in ("street", "city") if not result[field]]
    result["raw"] = clean(text or "")
    result["key"] = address_key(result)
    return result


_KEY_PREFIX = {"street_number": "s", "building_number": "b", "floor": "f",
               "apartment": "u", "postal_code": "p"}


def address_key(parts: dict) -> str:
    """مفتاح موحّد لمقارنة العناوين ومنع التكرار."""
    pieces = []
    for field in ("country", "governorate", "city", "district", "street", "street_number",
                  "building", "building_number", "floor", "apartment", "postal_code"):
        value = parts.get(field)
        if not value:
            continue
        prefix = _KEY_PREFIX.get(field)
        if prefix:
            pieces.append(f"{prefix}{to_ascii_digits(str(value))}")
        else:
            pieces.append(normalize_for_match(str(value)))
    return "|".join(pieces)


def format_address(parts: dict) -> str:
    """عنوان من سطر واحد منسّق من الحقول."""
    pieces = []
    for field in ("street", "building", "district", "city", "governorate"):
        value = parts.get(field)
        if value and value not in pieces:
            pieces.append(str(value))
    if parts.get("floor"):
        pieces.append(f"الدور {parts['floor']}")
    if parts.get("apartment"):
        pieces.append(f"شقة {parts['apartment']}")
    if parts.get("postal_code"):
        pieces.append(str(parts["postal_code"]))
    return "، ".join(pieces)
