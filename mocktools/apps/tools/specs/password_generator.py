import math
import secrets
import string
from typing import Any

from ..framework import BoolField, RangeField, ToolSpec


class PasswordGeneratorSpec(ToolSpec):
    slug        = 'password-generator'
    name        = 'Password Generator'
    icon        = 'bi-key-fill'
    category    = 'Security'
    color       = 'emerald'
    run_label   = 'Generate'
    run_icon    = 'bi-key-fill'
    output_type = 'string_list'
    modal_size  = 'modal-lg'

    inputs = [
        RangeField('length', 'Password Length',    min_value=8,  max_value=128, default=20),
        RangeField('count',  'Number to Generate', min_value=1,  max_value=20,  default=1),
        BoolField('use_upper',         'ABC — Uppercase',                         default=True),
        BoolField('use_lower',         'abc — Lowercase',                         default=True),
        BoolField('use_digits',        '123 — Digits',                            default=True),
        BoolField('use_symbols',       '!@# — Symbols',                           default=True),
        BoolField('exclude_ambiguous', 'Exclude ambiguous characters (0, O, l, 1, I)', default=False),
    ]

    @classmethod
    def audit_data(cls, validated: dict[str, Any]) -> dict[str, Any]:
        return {k: validated[k] for k in (
            'length', 'count', 'use_upper', 'use_lower',
            'use_digits', 'use_symbols', 'exclude_ambiguous',
        ) if k in validated}

    @classmethod
    def run(cls, *, length: int, count: int, use_upper: bool, use_lower: bool,
            use_digits: bool, use_symbols: bool, exclude_ambiguous: bool) -> dict:
        charset:        str       = ''
        required_chars: list[str] = []

        if use_upper:
            pool = string.ascii_uppercase
            if exclude_ambiguous:
                pool = pool.translate(str.maketrans('', '', 'IO'))
            charset += pool
            required_chars.append(secrets.choice(pool))

        if use_lower:
            pool = string.ascii_lowercase
            if exclude_ambiguous:
                pool = pool.translate(str.maketrans('', '', 'ilo'))
            charset += pool
            required_chars.append(secrets.choice(pool))

        if use_digits:
            pool = string.digits
            if exclude_ambiguous:
                pool = pool.translate(str.maketrans('', '', '01'))
            charset += pool
            required_chars.append(secrets.choice(pool))

        if use_symbols:
            pool = '!@#$%^&*()-_=+[]{}|;:,.<>?'
            charset += pool
            required_chars.append(secrets.choice(pool))

        if not charset:
            raise ValueError('Select at least one character set.')

        total_entropy = math.log2(len(charset)) * length

        def _one() -> str:
            remaining = length - len(required_chars)
            chars = required_chars[:] + [secrets.choice(charset) for _ in range(remaining)]
            for i in range(len(chars) - 1, 0, -1):
                j = secrets.randbelow(i + 1)
                chars[i], chars[j] = chars[j], chars[i]
            return ''.join(chars)

        return {
            'passwords':    [_one() for _ in range(count)],
            'entropy_bits': round(total_entropy, 1),
            'charset_size': len(charset),
        }
