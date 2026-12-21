import streamlit as st

from database.db import init_db
from database.seed import seed_demo_data_if_empty
from utils.style_helper import inject_custom_css

st.set_page_config(
    page_title="TravelMind · AI group trip planner",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()
seed_demo_data_if_empty()
inject_custom_css()

# Brand lives above the navigation list in the sidebar.
st.markdown(
    """
    <style>
    [data-testid="stSidebarNav"]::before {
        content: "✦  TravelMind";
        display: block; padding: 1.1rem 1.2rem .4rem; font-weight: 800; font-size: 1.35rem; letter-spacing: -.02em;
        background: linear-gradient(120deg, #7c5cff, #18c0d9); -webkit-background-clip: text; background-clip: text; color: transparent;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

navigation = st.navigation(
    {
        "": [
            st.Page("home.py", title="Home", url_path="home", icon="🏠", default=True),
        ],
        "Plan your trip": [
            st.Page("pages/2_Create_Group.py", title="Create Group", url_path="groups", icon="👥"),
            st.Page("pages/3_Group_Preferences.py", title="Preferences", url_path="preferences", icon="🎯"),
            st.Page("pages/4_Group_Decision_AI.py", title="Decision AI", url_path="decision", icon="🌍"),
            st.Page("pages/5_Trip_Planner.py", title="Trip Planner", url_path="planner", icon="🗺️"),
        ],
        "On the trip": [
            st.Page("pages/6_Expense_Tracker.py", title="Expenses", url_path="expenses", icon="💸"),
            st.Page("pages/9_Trip_Documents.py", title="Documents", url_path="documents", icon="📎"),
            st.Page("pages/10_Shared_Pinboard.py", title="Pinboard", url_path="pinboard", icon="📌"),
        ],
        "Insights": [
            st.Page("pages/8_Trip_Dashboard.py", title="Dashboard", url_path="dashboard", icon="🧭"),
            st.Page("pages/7_AI_Chat.py", title="AI Assistant", url_path="assistant", icon="🤖"),
        ],
    }
)

with st.sidebar:
    st.markdown(
        '<div class="tm-sidebar-note"><span class="tm-live"></span><b>Tip</b><br>'
        "Switch between light and dark mode from the <b>⋮ menu → Settings</b> (top right).</div>",
        unsafe_allow_html=True,
    )

navigation.run()
