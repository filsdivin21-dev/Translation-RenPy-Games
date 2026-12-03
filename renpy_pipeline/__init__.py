"""A standalone Ren'Py translation pipeline.

The package does not import, call or depend on Project Translator Py3.  It only
needs Python 3.10+ for extraction, masking, validation and generation; an
optional Ren'Py SDK is used by the integration test to lint generated files.
"""

from __future__ import annotations

__version__ = "0.1.0"

__all__ = ["__version__"]
