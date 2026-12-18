"""API dependency declarations."""

from src.domain.items import ItemSource


def get_item_source() -> ItemSource:
    """Provide the configured item source."""

    raise NotImplementedError("bound in create_app")
