KNOWN_PREFIXES = frozenset(
    {
        "FWC",
        "CC",
        "MEX",
        "RSA",
        "KOR",
        "CZE",
        "CAN",
        "BIH",
        "QAT",
        "SUI",
        "BRA",
        "MAR",
        "HAI",
        "SCO",
        "USA",
        "PAR",
        "AUS",
        "TUR",
        "GER",
        "CUW",
        "CIV",
        "ECU",
        "NED",
        "JPN",
        "SWE",
        "TUN",
        "BEL",
        "EGY",
        "IRN",
        "NZL",
        "ESP",
        "CPV",
        "KSA",
        "URU",
        "FRA",
        "SEN",
        "IRQ",
        "NOR",
        "ARG",
        "ALG",
        "AUT",
        "JOR",
        "POR",
        "COD",
        "UZB",
        "COL",
        "ENG",
        "CRO",
        "GHA",
        "PAN",
    }
)

DEFAULT_COUNTRY_STICKER_COUNT = 20
SPECIAL_STICKER_COUNTS = {"CC": 14}
SPECIAL_STICKER_NUMBERS = {"FWC": ["00", *[str(number) for number in range(1, 20)]]}


def sticker_count_for_prefix(prefix: str) -> int:
    return SPECIAL_STICKER_COUNTS.get(prefix, DEFAULT_COUNTRY_STICKER_COUNT)


def sticker_numbers_for_prefix(prefix: str) -> list[str]:
    if prefix in SPECIAL_STICKER_NUMBERS:
        return SPECIAL_STICKER_NUMBERS[prefix]
    return [str(number) for number in range(1, sticker_count_for_prefix(prefix) + 1)]


def normalize_sticker_number(prefix: str, raw_number: str | int) -> str | None:
    raw = str(raw_number)
    if raw == "00":
        number = "00"
    elif raw.isdigit():
        number = str(int(raw))
    else:
        return None

    if number not in sticker_numbers_for_prefix(prefix):
        return None
    return number


def sticker_code(prefix: str, raw_number: str | int) -> str | None:
    number = normalize_sticker_number(prefix, raw_number)
    if number is None:
        return None
    return f"{prefix} {number}"
