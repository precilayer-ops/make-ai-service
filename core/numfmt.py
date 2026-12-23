"""Indian digit grouping for rupee amounts in a finished answer.

A language model cannot be relied on to place commas the Indian way (it wrote 14,15,72,1485.43 for 1,41,57,21,485.43).
The digits it copies from the tools are right, so the commas are redone here in code, after the answer is written:
last three digits, then groups of two (1,47,00,05,300.00). Only the commas change, never a digit.

Applies to an amount written with the rupee sign, and, in an answer that has one, to other comma-grouped figures
(table cells such as 1,12,02,426.51). Years, ids, dates, decimals-only numbers and lakh/crore forms are left alone.
"""

import re

# A grouped figure ends in a group of three or more digits ("48,49,50" is a list, not a number) unless a decimal part follows
# ("₹24,52,58,30.04" is one amount), and never takes in the comma that follows it ("₹1,234, ₹5,678").
_RUPEE_AMOUNT = re.compile(r"(₹\s?)(\d+(?:,\d+)*,\d{3,}|\d+(?:,\d+)+(?=\.\d)|\d+)(\.\d+)?")
_BARE_GROUPED = re.compile(r"(?<![\w.,/-])(\d{1,3}(?:,\d+)*,\d{3,})(\.\d+)?(?!\w|,\d|\.\d)")


def _group(int_digits: str) -> str:
    digits = int_digits.replace(",", "")
    if len(digits) <= 3:
        return digits
    head, last3 = digits[:-3], digits[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts + [last3])


def indian_grouping(text: str, rupee_answer: bool = False) -> str:
    """Regroup rupee amounts (and the other comma-grouped figures of an answer that has one) in Indian style.
    rupee_answer: the text belongs to an answer that has a rupee amount elsewhere (a note added after it)."""
    if not text or ("₹" not in text and not rupee_answer):
        return text
    text = _RUPEE_AMOUNT.sub(lambda m: m.group(1) + _group(m.group(2)) + (m.group(3) or ""), text)
    return _BARE_GROUPED.sub(lambda m: _group(m.group(1)) + (m.group(2) or ""), text)
