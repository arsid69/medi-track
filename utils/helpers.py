# helpers.py — backward compat shim
# Everything has moved to utils/theme.py
from utils.theme import (
    apply_theme, sidebar_filters, kpi_row,
    render_sidebar_brand, page_header, section_header,
    stat_card, card, badge, risk_badge,
    PALETTE, COLOR_MAP, PLOTLY_LAYOUT,
    PRIMARY, SUCCESS, WARNING, DANGER, INFO,
    BG_CARD, BG_PAGE, BORDER, SHADOW, RADIUS,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED,
)
