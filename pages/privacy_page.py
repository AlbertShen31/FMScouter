"""Privacy policy page."""
from dash import register_page

from components.legal_docs import legal_layout

register_page(
    __name__,
    path="/privacy",
    name="Privacy policy",
    title="Privacy policy · FMScouter",
)

layout = legal_layout("privacy")
