import base64 as _b64

from ..framework import ChoiceField, TextAreaField, ToolSpec


class Base64Spec(ToolSpec):
    slug        = 'base64'
    name        = 'Base64'
    icon        = 'bi-file-binary-fill'
    category    = 'Security'
    color       = 'emerald'
    run_label   = 'Convert'
    run_icon    = 'bi-file-binary-fill'
    output_type = 'text_block'
    auto_run    = True

    inputs = [
        ChoiceField('mode',    'Mode',    choices=['encode', 'decode'],       labels=['Encode', 'Decode'],   default='encode'),
        ChoiceField('variant', 'Variant', choices=['standard', 'urlsafe'],    labels=['Standard', 'URL-safe'], default='standard'),
        TextAreaField('text',  'Input',   required=True, rows=4,
                      placeholder='Enter text to encode…'),
    ]
    audit_inputs = ('mode', 'variant')

    @classmethod
    def run(cls, *, mode: str, variant: str, text: str) -> dict:
        if mode == 'encode':
            raw    = text.encode('utf-8')
            result = (_b64.urlsafe_b64encode(raw) if variant == 'urlsafe'
                      else _b64.b64encode(raw)).decode('ascii')
        else:
            padded = text.strip() + '=' * (-len(text.strip()) % 4)
            raw    = (_b64.urlsafe_b64decode(padded) if variant == 'urlsafe'
                      else _b64.b64decode(padded))
            result = raw.decode('utf-8')
        return {'result': result, 'mode': mode}
