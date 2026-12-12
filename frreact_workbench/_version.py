"""Single source of the current FRReact_front product version.

This module is intentionally dependency-free so tools, installers, document
renderers and tests can read the product version without importing the GUI,
NumPy arrays or the Dragonfly bridge.

Display form: ``FRReact_front v1.0``
Registration form: ``V1.0``
Git tag form: ``v1.0``
"""

PRODUCT_VERSION = "1.0"
__version__ = PRODUCT_VERSION

__all__ = ["PRODUCT_VERSION", "__version__"]
