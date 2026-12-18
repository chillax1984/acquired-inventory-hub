"""Tests for API dependency declarations."""

import pytest

from src.api.dependencies import get_item_source


def test_get_item_source_requires_application_binding() -> None:
    """The application must bind the item-source dependency."""

    with pytest.raises(NotImplementedError, match="bound in create_app"):
        get_item_source()
