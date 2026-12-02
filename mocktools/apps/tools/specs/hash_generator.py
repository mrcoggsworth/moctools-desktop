import hashlib
import hmac as _hmac
from typing import Any

from ..framework import TextAreaField, TextField, ToolSpec


class HashGeneratorSpec(ToolSpec):
    slug        = 'hash-generator'
    name        = 'Hash Generator'
    icon        = 'bi-fingerprint'
    category    = 'Security'
    color       = 'indigo'
    run_label   = 'Hash'
    run_icon    = 'bi-fingerprint'
    output_type = 'dict_table'
    auto_run    = True

    inputs = [
        TextAreaField('text',     'Input Text', required=True, rows=4),
        TextField(    'hmac_key', 'HMAC Key',   required=False,
                      placeholder='Optional secret key — enables HMAC mode'),
    ]

    _ALGOS = {
        'MD5':     hashlib.md5,
        'SHA-1':   hashlib.sha1,
        'SHA-256': hashlib.sha256,
        'SHA-512': hashlib.sha512,
        'BLAKE2b': hashlib.blake2b,
    }

    @classmethod
    def audit_data(cls, validated: dict[str, Any]) -> dict[str, Any]:
        return {
            'text_len':  len(validated.get('text', '')),
            'hmac_mode': bool(validated.get('hmac_key', '')),
        }

    @classmethod
    def run(cls, *, text: str, hmac_key: str = '') -> dict:
        data    = text.encode('utf-8')
        results = {}
        if hmac_key:
            key = hmac_key.encode('utf-8')
            for name, algo in cls._ALGOS.items():
                if name == 'BLAKE2b':
                    results[name] = hashlib.blake2b(data, key=key[:64]).hexdigest()
                else:
                    results[name] = _hmac.new(key, data, algo).hexdigest()
        else:
            for name, algo in cls._ALGOS.items():
                results[name] = algo(data).hexdigest()
        return {'hashes': results, 'hmac_mode': bool(hmac_key)}
