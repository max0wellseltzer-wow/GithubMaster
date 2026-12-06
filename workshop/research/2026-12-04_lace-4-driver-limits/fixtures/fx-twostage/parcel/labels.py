"""Address block and label text for printed parcel labels."""

LINE_WIDTH = 32
COUNTRY_NAMES = {"GB": "UNITED KINGDOM", "DE": "GERMANY", "FR": "FRANCE", "US": "UNITED STATES"}


def normalise_postcode(raw: str, country: str) -> str:
    """Upper-case a postcode and put a single space before the last three characters for GB."""
    cleaned = "".join(raw.split()).upper()
    if country == "GB" and len(cleaned) > 3:
        return f"{cleaned[:-3]} {cleaned[-3:]}"
    return cleaned


def wrap_line(text: str, width: int = LINE_WIDTH) -> list:
    """Split text into lines no longer than width, breaking on spaces where possible."""
    if width < 1:
        raise ValueError("width must be positive")
    words = text.split()
    lines, current = [], ""
    for word in words:
        while len(word) > width:
            if current:
                lines.append(current)
                current = ""
            lines.append(word[:width])
            word = word[width:]
        if not current:
            current = word
        elif len(current) + 1 + len(word) <= width:
            current = f"{current} {word}"
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def address_block(name: str, street: str, city: str, postcode: str, country: str) -> list:
    """Printable address lines, upper-cased, with the country name last."""
    lines = []
    for part in (name, street, city):
        lines.extend(wrap_line(part.upper()))
    lines.append(normalise_postcode(postcode, country))
    lines.append(COUNTRY_NAMES.get(country, country.upper()))
    return lines


def label_text(tracking: str, service: str, block: list) -> str:
    """A boxed plain-text label with the tracking number and service on top."""
    inner = max([len(tracking), len(service)] + [len(line) for line in block] + [10])
    border = "+" + "-" * (inner + 2) + "+"
    rows = [f"| {tracking.ljust(inner)} |", f"| {service.ljust(inner)} |", border]
    rows += [f"| {line.ljust(inner)} |" for line in block]
    return "\n".join([border] + rows + [border])


def split_barcode(code: str, group: int = 4) -> str:
    """Group a barcode into blocks of `group` characters separated by hyphens."""
    if group < 1:
        raise ValueError("group must be positive")
    return "-".join(code[i:i + group] for i in range(0, len(code), group))


def shorten_service(name: str) -> str:
    """Abbreviate common service names so they fit on the label header."""
    table = {"Standard": "STD", "Express": "EXP", "Next Day": "ND", "Economy": "ECO"}
    return table.get(name, name[:8].upper())
