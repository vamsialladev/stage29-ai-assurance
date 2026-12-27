"""The list of stages, in the order they run. The last one is this repository's own. The others are earlier stages
whose exports it reads: `demo` rebuilds them first, and nothing here shows their pages."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from importlib import import_module
from typing import Any


@dataclass(frozen=True)
class Stage:
    """Everything is named as text and loaded when it is used, so `reset` does not import every stage.

    `demo` is "module:function" and returns 0 or None when it worked. `snapshot` is "module:function" and returns
    {file name: text}. `scenarios` is a module with `run_all()`. `web` is a module with
    PREFIX, `api`, `page` and `site`; it may also have `attach(app)` and `lands(who)`.
    """

    number: int
    title: str
    demo: str
    snapshot: str | None
    scenarios: str
    web: str | None = None


STAGES = (
    Stage(23, "Ledgerline", "meridian.cli:demo_23", None,
          "meridian.stages.s23_scenarios"),
    Stage(24, "Dispute agent", "meridian.cli:demo_24", None,
          "meridian.stages.s24_scenarios"),
    Stage(28, "Operations", "meridian.cli:demo_28", None,
          "meridian.stages.s28_scenarios"),
    Stage(22, "Governance", "meridian.cli:demo_22", None,
          "meridian.stages.s22_scenarios"),
    Stage(29, "Assurance", "meridian.cli:demo_29", "meridian.web.snapshot:build_29",
          "meridian.stages.s29_scenarios", web="meridian.web.stage29"),
)


def get(number: int) -> Stage:
    for s in STAGES:
        if s.number == number:
            return s
    raise ValueError(f"there is no stage {number}")


def function(name: str) -> Callable[..., Any]:
    module, _, attribute = name.partition(":")
    return getattr(import_module(module), attribute)
