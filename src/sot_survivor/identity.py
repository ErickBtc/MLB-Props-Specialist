from __future__ import annotations

import re
import unicodedata


class IdentityConflictError(ValueError):
    pass


class UnknownIdentityError(KeyError):
    pass


def slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "-", ascii_value).strip("-")


class IdentityResolver:
    def __init__(self) -> None:
        self._aliases: dict[str, str] = {}

    def add(self, canonical_name: str, aliases: list[str] | tuple[str, ...] = ()) -> str:
        identity = slugify(canonical_name)
        for raw_alias in (canonical_name, *aliases):
            alias = slugify(raw_alias)
            existing = self._aliases.get(alias)
            if existing is not None and existing != identity:
                raise IdentityConflictError(
                    f"Alias conflict for {raw_alias!r}: {existing!r} and {identity!r}"
                )
            self._aliases[alias] = identity
        return identity

    def resolve(self, value: str) -> str:
        alias = slugify(value)
        try:
            return self._aliases[alias]
        except KeyError as exc:
            raise UnknownIdentityError(value) from exc

    def to_dict(self) -> dict[str, str]:
        return dict(sorted(self._aliases.items()))

