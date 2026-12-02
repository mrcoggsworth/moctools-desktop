"""
ToolSpec framework — schema-driven tool definitions.

Adding a new tool:
  1. Create apps/tools/specs/<slug>.py with a ToolSpec subclass
  2. Register it in apps/tools/specs/__init__.py SPEC_REGISTRY
  3. Add its metadata to apps/tools/registry.py TOOLS list
  No new view, URL, serializer, modal, or per-tool JS needed.
"""

from __future__ import annotations

from dataclasses import dataclass, field as dc_field
from typing import Any, ClassVar


# ── Field base ────────────────────────────────────────────────────────────────

@dataclass
class _FieldBase:
    name: str
    label: str
    required: bool = True
    help_text: str = ''

    @property
    def template_name(self) -> str:
        return f'tools/_fields/{self.field_type}.html'  # type: ignore[attr-defined]

    def coerce(self, raw: Any) -> Any:
        return raw


# ── Concrete field types ──────────────────────────────────────────────────────

@dataclass
class TextAreaField(_FieldBase):
    field_type: ClassVar[str] = 'textarea'
    rows: int = 4
    placeholder: str = ''
    monospace: bool = False

    def coerce(self, raw: Any) -> str:
        return str(raw) if raw is not None else ''


@dataclass
class TextField(_FieldBase):
    field_type: ClassVar[str] = 'text'
    required: bool = False
    placeholder: str = ''

    def coerce(self, raw: Any) -> str:
        return str(raw) if raw is not None else ''


@dataclass
class ChoiceField(_FieldBase):
    """Radio-style chip group — exactly one option selected."""
    field_type: ClassVar[str] = 'chips'
    choices: list[str] = dc_field(default_factory=list)
    labels: list[str] = dc_field(default_factory=list)  # display labels; falls back to choices
    default: str = ''

    def coerce(self, raw: Any) -> str:
        value = str(raw) if raw is not None else self.default
        if value not in self.choices:
            raise ValueError(f'{self.label} must be one of: {", ".join(self.choices)}.')
        return value

    def choice_pairs(self) -> list[tuple[str, str]]:
        """Return [(value, display_label), ...]."""
        labels = self.labels or self.choices
        return list(zip(self.choices, labels))


@dataclass
class BoolField(_FieldBase):
    """Single checkbox chip."""
    field_type: ClassVar[str] = 'toggle'
    required: bool = False
    default: bool = False

    def coerce(self, raw: Any) -> bool:
        if isinstance(raw, bool):
            return raw
        return str(raw).lower() in ('true', '1', 'on', 'yes')


@dataclass
class RangeField(_FieldBase):
    """Range slider with live display."""
    field_type: ClassVar[str] = 'range'
    min_value: int = 0
    max_value: int = 100
    default: int = 50

    def coerce(self, raw: Any) -> int:
        try:
            v = int(raw)
        except (TypeError, ValueError):
            raise ValueError(f'{self.label} must be an integer.')
        if v < self.min_value:
            raise ValueError(f'{self.label} must be at least {self.min_value}.')
        if v > self.max_value:
            raise ValueError(f'{self.label} must be at most {self.max_value}.')
        return v


# ── ToolSpec ──────────────────────────────────────────────────────────────────

class ToolSpec:
    """
    Base class for schema-driven tools.

    Subclasses declare `inputs` (a list of field instances) and implement
    `run(**validated_inputs) -> dict`.  The framework handles the rest:
    modal HTML, browser view, REST API endpoint, audit logging.

    output_type controls how the generic JS renderer displays results:
      'text_block'  — single copyable textarea  (base64)
      'dict_table'  — key → value rows with per-row copy  (hash-generator)
      'string_list' — list of copyable strings + optional stats  (password-generator)
    """

    # ── Required class-level declarations ─────────────────────────────────────
    slug:     ClassVar[str]
    name:     ClassVar[str]
    icon:     ClassVar[str]
    category: ClassVar[str]
    color:    ClassVar[str]
    inputs:   ClassVar[list[_FieldBase]]

    # ── Optional overrides ────────────────────────────────────────────────────
    modal_size:  ClassVar[str]  = 'modal-lg'
    run_label:   ClassVar[str]  = 'Run'
    run_icon:    ClassVar[str]  = 'bi-play-fill'
    output_type: ClassVar[str]  = 'text_block'
    auto_run:    ClassVar[bool] = False      # debounced re-run on input change

    # field names whose exact values appear in the audit log;
    # text/textarea fields always log length only regardless of this list
    audit_inputs: ClassVar[tuple[str, ...]] = ()

    # ── Framework methods (do not override unless needed) ─────────────────────

    @classmethod
    def validate(cls, data: dict[str, Any]) -> dict[str, Any]:
        """Validate and coerce raw POST/JSON data against the spec's inputs."""
        validated: dict[str, Any] = {}
        for f in cls.inputs:
            raw = data.get(f.name)
            if f.required and (raw is None or raw == ''):
                raise ValueError(f'{f.label} is required.')
            try:
                validated[f.name] = f.coerce(raw)
            except ValueError:
                raise
        return validated

    @classmethod
    def audit_data(cls, validated: dict[str, Any]) -> dict[str, Any]:
        """Build the dict logged to AuditLog.inputs."""
        result: dict[str, Any] = {}
        for f in cls.inputs:
            v = validated.get(f.name)
            if isinstance(f, (TextAreaField, TextField)):
                result[f'{f.name}_len'] = len(str(v)) if v else 0
            else:
                result[f.name] = v
        # Explicit audit_inputs override with exact values
        for name in cls.audit_inputs:
            if name in validated:
                result[name] = validated[name]
        return result

    # ── Override in subclass ──────────────────────────────────────────────────

    @classmethod
    def run(cls, **kwargs: Any) -> dict[str, Any]:
        raise NotImplementedError
