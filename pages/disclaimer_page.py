"""Unofficial fan-tool disclaimer page."""
from dash import register_page

from components.legal_docs import legal_layout

register_page(
    __name__,
    path="/disclaimer",
    name="Disclaimer",
    title="Disclaimer · FMScouter",
)

layout = legal_layout("disclaimer")
