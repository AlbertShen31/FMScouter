"""Legal index for a published FMScouter site."""
from dash import register_page

from components.legal_docs import legal_layout

register_page(
    __name__,
    path="/legal",
    name="Legal",
    title="Legal · FMScouter",
)

layout = legal_layout()
