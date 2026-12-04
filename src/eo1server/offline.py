"""The offline copy: which picture renditions the frame keeps for when the server is unreachable.
See docs/adr/0001-server-offline-copy-replaces-github-gallery.md.

Owned by the cycle work. Contract:

    choose(candidates: Iterable[tuple[str, int]], budget_bytes: int) -> list[str]
        candidates: (id, size in bytes) of picture renditions from switched-on albums.
        Returns the ids to offer, whose sizes sum to at most budget_bytes. Pure and STABLE: the choice depends on
        each id alone (rank by a hash of the id), so adding or removing one candidate changes the choice by at
        most that one item plus whatever falls off/fits at the budget edge; the same input always gives the same
        output, in the same order. Greedy in rank order, skipping items that don't fit but continuing with later
        smaller ones.
"""
from __future__ import annotations

from collections.abc import Iterable


def choose(candidates: Iterable[tuple[str, int]], budget_bytes: int) -> list[str]:
    raise NotImplementedError
