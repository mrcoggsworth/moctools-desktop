"""
Tool spec registry — maps slug → ToolSpec subclass.

Import order matters: each module registers itself by being imported here.
"""

from .base64 import Base64Spec
from .hash_generator import HashGeneratorSpec
from .password_generator import PasswordGeneratorSpec

SPEC_REGISTRY: dict[str, type] = {
    spec.slug: spec
    for spec in [
        Base64Spec,
        HashGeneratorSpec,
        PasswordGeneratorSpec,
    ]
}
