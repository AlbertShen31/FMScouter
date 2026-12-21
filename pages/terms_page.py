"""Terms of use page."""
from dash import register_page

from components.legal_docs import legal_layout

register_page(
    __name__,
    path="/terms",
    name="Terms of use",
    title="Terms of use · FMScouter",
)

layout = legal_layout("terms")
