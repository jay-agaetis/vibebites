"""
Styling utilities for VibeBites Streamlit application.
Provides functions to apply custom CSS and color theming.
"""

import streamlit as st
import os
from pathlib import Path


def load_css(css_file_path: str = None) -> str:
    """
    Load CSS from file.

    Args:
        css_file_path: Path to CSS file. If None, loads default custom.css

    Returns:
        CSS string
    """
    if css_file_path is None:
        # Default to custom.css in src/styles
        base_dir = Path(__file__).parent.parent
        css_file_path = base_dir / "styles" / "custom.css"

    try:
        with open(css_file_path, 'r') as f:
            return f.read()
    except FileNotFoundError:
        st.warning(f"CSS file not found: {css_file_path}")
        return ""


def inject_custom_css(css_file_path: str = None):
    """
    Inject custom CSS into Streamlit app.

    Args:
        css_file_path: Optional path to CSS file. Uses default if not provided.
    """
    css = load_css(css_file_path)
    if css:
        st.markdown(f'<style>{css}</style>', unsafe_allow_html=True)


def apply_color_scheme():
    """
    Apply VibeBites light coffee color scheme with inline CSS.
    This is a lightweight alternative to loading the full CSS file.
    """
    color_css = """
    <style>
    :root {
        --color-latte: #D4A574;
        --color-espresso: #6B4423;
        --color-mocha: #8B6F47;
        --color-cream: #FFF8F0;
        --color-cappuccino: #E8D5C4;
    }

    .stMetric {
        background-color: #F5F0EA;
        padding: 15px;
        border-radius: 10px;
        border: 1px solid #DCBCA0;
    }

    .stButton > button {
        background-color: #C99559;
        color: white;
        border-radius: 6px;
        border: none;
        transition: all 0.3s ease;
    }

    .stButton > button:hover {
        background-color: #B47F43;
        box-shadow: 0 4px 8px rgba(212, 165, 116, 0.3);
    }

    h1 {
        color: #6B4423 !important;
        border-bottom: 2px solid #C99559;
        padding-bottom: 0.5rem;
    }

    a {
        color: #B47F43 !important;
    }

    a:hover {
        color: #9F6A2E !important;
    }
    </style>
    """
    st.markdown(color_css, unsafe_allow_html=True)


def create_colored_box(content: str, bg_color: str = None, text_color: str = None,
                       border_color: str = None, padding: str = "1rem",
                       border_radius: str = "8px") -> str:
    """
    Create a styled colored box with custom colors.

    Args:
        content: HTML content to display in the box
        bg_color: Background color (hex or CSS color name)
        text_color: Text color (hex or CSS color name)
        border_color: Border color (hex or CSS color name)
        padding: CSS padding value
        border_radius: CSS border radius value

    Returns:
        HTML string for the colored box
    """
    from utils.colors import COLORS, CAPPUCCINO_SHADES, LATTE_SHADES, ESPRESSO_SHADES

    # Default colors from light coffee palette
    bg_color = bg_color or CAPPUCCINO_SHADES[200]  # Light cappuccino background
    text_color = text_color or ESPRESSO_SHADES[500]  # Dark espresso text
    border_color = border_color or LATTE_SHADES[500]  # Latte border

    style = f"""
        background-color: {bg_color};
        color: {text_color};
        border: 1px solid {border_color};
        padding: {padding};
        border-radius: {border_radius};
    """

    return f'<div style="{style}">{content}</div>'


def create_metric_card(title: str, value: str, delta: str = None,
                       delta_color: str = None) -> str:
    """
    Create a custom metric card with VibeBites light coffee styling.

    Args:
        title: Metric title
        value: Metric value
        delta: Optional delta/change value
        delta_color: Color for delta (default: latte accent)

    Returns:
        HTML string for the metric card
    """
    from utils.colors import COLORS, LATTE_SHADES, CAPPUCCINO_SHADES, MOCHA_SHADES, ESPRESSO_SHADES

    delta_color = delta_color or LATTE_SHADES[600]

    delta_html = ""
    if delta:
        delta_html = f'<div style="color: {delta_color}; font-size: 0.9rem; margin-top: 0.5rem;">{delta}</div>'

    return f"""
    <div style="
        background-color: {CAPPUCCINO_SHADES[200]};
        border: 1px solid {CAPPUCCINO_SHADES[400]};
        border-radius: 10px;
        padding: 1rem;
        margin: 0.5rem 0;
    ">
        <div style="color: {MOCHA_SHADES[600]}; font-size: 0.85rem; margin-bottom: 0.5rem;">
            {title}
        </div>
        <div style="color: {ESPRESSO_SHADES[500]}; font-size: 1.75rem; font-weight: 600;">
            {value}
        </div>
        {delta_html}
    </div>
    """


def create_badge(text: str, color: str = "primary") -> str:
    """
    Create a colored badge with light coffee theme.

    Args:
        text: Badge text
        color: Color scheme - 'primary', 'secondary', or hex color

    Returns:
        HTML string for the badge
    """
    from utils.colors import COLORS, LATTE_SHADES, MOCHA_SHADES, ESPRESSO_SHADES

    color_map = {
        'primary': LATTE_SHADES[500],
        'secondary': MOCHA_SHADES[500],
        'success': LATTE_SHADES[600],
        'info': MOCHA_SHADES[600],
    }

    bg_color = color_map.get(color, color)

    return f"""
    <span style="
        background-color: {bg_color};
        color: white;
        padding: 0.25rem 0.75rem;
        border-radius: 12px;
        font-size: 0.85rem;
        font-weight: 500;
        display: inline-block;
        margin: 0.25rem;
    ">{text}</span>
    """


def get_streamlit_theme_css() -> str:
    """
    Generate CSS to match Streamlit's light coffee theme configuration.

    Returns:
        CSS string with light theme colors
    """
    return """
    <style>
    /* VibeBites Light Coffee Theme Colors */
    .main {
        background-color: #FFF8F0;
    }

    .sidebar .sidebar-content {
        background-color: #E8D5C4;
    }

    /* Override Streamlit default colors for light mode */
    .stApp {
        background-color: #FFF8F0;
        color: #6B4423;
    }
    </style>
    """
