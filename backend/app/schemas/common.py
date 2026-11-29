import re

from pydantic import AfterValidator
from typing import Annotated


def normalize_phone(value: str) -> str:
    """Keep digits only; a bare 10-digit Indian mobile number gets the 91 country code."""
    digits = re.sub(r"\D", "", value or "")
    if len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 10:
        digits = "91" + digits
    if not 11 <= len(digits) <= 15:
        raise ValueError("Enter a valid phone number")
    return digits


Phone = Annotated[str, AfterValidator(normalize_phone)]
