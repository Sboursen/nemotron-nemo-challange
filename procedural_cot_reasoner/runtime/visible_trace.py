"""Retired runtime formula-replay entry point."""

from __future__ import annotations


def build_visible_trace(*_args: object, **_kwargs: object) -> object:
    raise RuntimeError("Formula replay is only available through PrivateSolver.solve")


__all__ = ["build_visible_trace"]
