"""Tracking numbers: a prefix, a serial and a Luhn check digit."""

PREFIX_LENGTH = 2
SERIAL_LENGTH = 9


def luhn_check_digit(digits: str) -> int:
    """The Luhn check digit that makes the full digit string valid."""
    if not digits.isdigit():
        raise ValueError("digits must be numeric")
    total = 0
    # Double every second digit counting from the right, starting with the rightmost input digit.
    for position, char in enumerate(reversed(digits)):
        value = int(char)
        if position % 2 == 0:
            value *= 2
            if value > 9:
                value -= 9
        total += value
    return (10 - total % 10) % 10


def is_luhn_valid(digits: str) -> bool:
    """True when the whole string, check digit included, passes the Luhn test."""
    if not digits.isdigit() or len(digits) < 2:
        return False
    return luhn_check_digit(digits[:-1]) == int(digits[-1])


def make_tracking_number(prefix: str, serial: int) -> str:
    """Build a tracking number such as 'TK000123456' plus one Luhn digit."""
    if len(prefix) != PREFIX_LENGTH or not prefix.isalpha() or not prefix.isupper():
        raise ValueError("prefix must be two upper-case letters")
    if not 0 <= serial < 10 ** SERIAL_LENGTH:
        raise ValueError("serial out of range")
    body = f"{serial:0{SERIAL_LENGTH}d}"
    numeric = "".join(str(ord(c) - ord("A") + 1).zfill(2) for c in prefix) + body
    return f"{prefix}{body}{luhn_check_digit(numeric)}"


def parse_tracking_number(code: str) -> tuple:
    """Split a tracking number into (prefix, serial) after checking its digit."""
    code = code.strip().upper()
    if len(code) != PREFIX_LENGTH + SERIAL_LENGTH + 1:
        raise ValueError("wrong length for a tracking number")
    prefix, body = code[:PREFIX_LENGTH], code[PREFIX_LENGTH:-1]
    if not prefix.isalpha() or not body.isdigit():
        raise ValueError("tracking number has the wrong characters")
    numeric = "".join(str(ord(c) - ord("A") + 1).zfill(2) for c in prefix) + body
    if luhn_check_digit(numeric) != int(code[-1]):
        raise ValueError("check digit does not match")
    return prefix, int(body)


def format_for_humans(code: str) -> str:
    """Insert spaces every four characters, for reading out loud."""
    code = code.strip().upper()
    return " ".join(code[i:i + 4] for i in range(0, len(code), 4))


def sequence(prefix: str, start: int, count: int) -> list:
    """A run of consecutive tracking numbers under one prefix."""
    if count < 0:
        raise ValueError("count must not be negative")
    return [make_tracking_number(prefix, start + i) for i in range(count)]
