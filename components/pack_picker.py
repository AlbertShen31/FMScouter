"""Reusable pack selector + Edit link for card headers and toolbars."""
from __future__ import annotations

from typing import Any

from dash import html
import dash_bootstrap_components as dbc


def section_card_header(
    title: str,
    *,
    trailing: Any = None,
    next_badge: bool = False,
    class_name: str = "rs-card-header-row",
) -> dbc.CardHeader:
    """Card header with title on the left and optional trailing controls."""
    title_children: list = [html.Span(title)]
    if next_badge:
        title_children.append(html.Span("Next", className="rs-next-badge"))
    left = html.Div(title_children, className="rs-card-header-title")
    children: list = [left]
    if trailing is not None:
        children.append(trailing)
    return dbc.CardHeader(children, className=class_name)
