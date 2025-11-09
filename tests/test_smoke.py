import importlib


def test_core_importable():
    # basic smoke test to ensure core imports without syntax errors
    # canonical core is now at tools.core
    mod = importlib.import_module('tools.core')
    assert hasattr(mod, 'AccountProcessor')
