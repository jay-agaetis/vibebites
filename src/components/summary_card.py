"""
Summary Card Component
Renders summary cards for the dashboard with click-to-detail functionality.
"""

import streamlit as st
from datetime import datetime
from typing import Dict, Any
import html


def render_summary_card(summary: Dict[str, Any], card_key: str = None) -> None:
    """
    Render a clickable summary card with metrics and preview using native Streamlit components.

    Args:
        summary: Summary dictionary from database
        card_key: Unique key for the card component
    """
    # Extract data
    channel_name = summary.get('channel_name', 'Unknown')
    channel_id = summary.get('channel_id', '')
    markdown = summary.get('markdown', '')
    last_refresh = summary.get('last_refresh_ts', 0)
    time_start = summary.get('time_start', 0)
    time_end = summary.get('time_end', 0)

    # Generate snippet (first 150 chars) and clean up markdown
    snippet = markdown[:150] + "..." if len(markdown) > 150 else markdown
    snippet = snippet.replace('#', '').replace('*', '').strip()

    # Format last refresh time
    if last_refresh:
        refresh_time = datetime.fromtimestamp(last_refresh).strftime('%b %d, %Y %I:%M %p')
    else:
        refresh_time = "Never"

    # Create container for card
    with st.container():
        # Channel name
        st.subheader(f"#{channel_name}")

        # Summary snippet
        st.write(snippet)

        # Timestamp
        st.caption(refresh_time)

        # View details button
        button_key = card_key or f"card_{channel_id}_{time_start}"
        if st.button("View Details", key=button_key, use_container_width=True):
            # Store summary data in session state for detail page
            st.session_state.selected_summary = summary
            st.session_state.detail_channel_id = channel_id
            st.session_state.detail_time_start = time_start
            st.session_state.detail_time_end = time_end
            # Navigate to detail page
            st.switch_page("pages/3_📄_Summary_Detail.py")

        st.divider()


def render_summary_cards_grid(summaries: list[Dict[str, Any]]) -> None:
    """
    Render multiple summary cards in a responsive grid layout.

    Args:
        summaries: List of summary dictionaries
    """
    if not summaries:
        st.info("No summaries available. Go to Settings to subscribe to channels and generate summaries.")
        return

    # Masonry-style layout using columns
    # Distribute cards across 2-3 columns based on screen size
    num_cols = min(3, len(summaries))
    cols = st.columns(num_cols)

    # Distribute cards across columns
    for idx, summary in enumerate(summaries):
        col_idx = idx % num_cols
        with cols[col_idx]:
            render_summary_card(summary, card_key=f"summary_card_{idx}")


def render_empty_state():
    """Render empty state when no summaries are available."""
    st.info("No channel summaries yet. Go to Settings to subscribe to channels and generate summaries!")

    if st.button("Go to Settings", type="primary", use_container_width=True):
        st.switch_page("pages/2_⚙️_Settings.py")


def render_loading_skeleton(num_cards: int = 3):
    """
    Render loading skeleton for cards while data is being fetched.

    Args:
        num_cards: Number of skeleton cards to display
    """
    cols = st.columns(min(3, num_cards))
    for idx in range(num_cards):
        with cols[idx % 3]:
            with st.container():
                st.write("Loading...")
                st.divider()
