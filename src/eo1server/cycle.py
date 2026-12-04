"""The cycle: which item is on screen now and for how long. Pure logic, no I/O; the clock is injected.

Owned by the cycle work. Contract:

    Cycle(display_seconds: float, now: Callable[[], float] = time.time, rng: random.Random | None = None)

    cycle.sync(ids: Iterable[str]) -> None
        The set of playable item ids right now (ready files in switched-on albums). Ids not in the cycle yet are
        put into the REST of the current cycle at random places (never before the current position). Ids no
        longer playable leave the cycle at once; if the current one leaves, the next one starts now.
        An empty set leaves nothing on screen (current() -> None).

    cycle.current() -> Now | None
        Advances by wall-clock time first: when the current item's display time is used up, the next one starts
        at the moment the previous one ended (so the timing doesn't drift with poll times). After a long gap
        (server down for days) it must not loop millions of times: skip ahead arithmetically.
        At the end of a cycle a new one starts in a fresh shuffled order that never begins with the item that
        just ended (if there are at least 2 items).

    cycle.peek_next() -> str | None       the id that will follow the current one (for the frame's prefetch)
    cycle.next() -> Now | None            on to the next item in the cycle; restarts the display time
    cycle.prev() -> Now | None            back to what was actually on screen before (history, at most 200 deep,
                                          skipping ids that are no longer playable); restarts the display time.
                                          With no history: stays on the current item and restarts its time.
    cycle.display_seconds                  settable property; takes effect for the current item at once
                                          (remaining = new display time - time already shown, floored at 0)

    cycle.to_dict() -> dict / Cycle.from_dict(d, now=..., rng=...) -> Cycle
        JSON-safe, so the frame resumes where it left off after a restart.

    Now: frozen dataclass(id: str, started_at: float, remaining: float)  # remaining seconds, >= 0
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Now:
    id: str
    started_at: float
    remaining: float


class Cycle:
    def __init__(self, *args, **kwargs):
        raise NotImplementedError
