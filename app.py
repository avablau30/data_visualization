import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# ──────────────────────────────────────────────
# Page config
# ──────────────────────────────────────────────
st.set_page_config(
    page_title="Find Your Sound 🎵",
    page_icon="🎵",
    layout="wide",
)

# ──────────────────────────────────────────────
# Clean dark theme CSS
# ──────────────────────────────────────────────
st.markdown("""
<style>
    .stApp { background: #121212; color: #ffffff; }
    .hero { text-align: center; padding: 2rem 1rem 0.5rem; }
    .hero h1 { font-size: 2.6rem; font-weight: 900; color: #1DB954; margin-bottom: 0.2rem; }
    .hero p  { font-size: 1rem; color: #b3b3b3; }
    #MainMenu, footer, header { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────────
# Load data (cached)
# ──────────────────────────────────────────────
@st.cache_data
def load_data():
    df = pd.read_csv("spotify_cleaned.csv")
    df = df.dropna(subset=["track_name", "artists", "danceability",
                           "energy", "valence", "track_id"])
    return df

df = load_data()

# ──────────────────────────────────────────────
# Callbacks — reset downstream state on change
# ──────────────────────────────────────────────
def on_slider_change():
    """When any slider moves → reset artist dropdown & song selection."""
    st.session_state["artist_filter"] = "All"
    st.session_state.pop("song_picker", None)
    st.session_state.pop("song_chart", None)

def on_artist_change():
    """When artist dropdown changes → reset song selection."""
    st.session_state.pop("song_picker", None)
    st.session_state.pop("song_chart", None)

def on_song_pick():
    """When selectbox changes → clear chart selection so it doesn't override."""
    st.session_state.pop("song_chart", None)

# ──────────────────────────────────────────────
# Hero
# ──────────────────────────────────────────────
st.markdown("""
<div class="hero">
    <h1>🎵 Find Your Sound</h1>
    <p>Move the sliders to set your vibe, then explore your matches.</p>
</div>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────────
# Sliders (1–10 scale, side by side)
# ──────────────────────────────────────────────
st.markdown("### 🎚️ Set Your Vibe")

col_e, col_d, col_v = st.columns(3)
with col_e:
    energy = st.slider("⚡ Energy", 1, 10, 5,
                        key="energy_slider", on_change=on_slider_change)
with col_d:
    danceability = st.slider("💃 Danceability", 1, 10, 5,
                              key="dance_slider", on_change=on_slider_change)
with col_v:
    valence = st.slider("😊 Valence (Mood)", 1, 10, 5,
                         key="valence_slider", on_change=on_slider_change)

# Normalize to 0-1 for matching against dataset
e_norm = energy / 10.0
d_norm = danceability / 10.0
v_norm = valence / 10.0

# ──────────────────────────────────────────────
# Compute match scores (Euclidean distance → %)
# ──────────────────────────────────────────────
max_dist = np.sqrt(3)  # max distance in 3-D unit cube
df["match_score"] = (
    1 - np.sqrt(
        (df["energy"] - e_norm) ** 2
        + (df["danceability"] - d_norm) ** 2
        + (df["valence"] - v_norm) ** 2
    ) / max_dist
) * 100
df["match_score"] = df["match_score"].round(1)

# Top 25 songs power the artist dropdown
top25 = df.nlargest(25, ["match_score", "popularity"])

# ──────────────────────────────────────────────
# Recommended Artists dropdown (from top-25 pool)
# ──────────────────────────────────────────────
artist_list = top25["artists"].value_counts().index.tolist()[:15]

if "artist_filter" not in st.session_state:
    st.session_state["artist_filter"] = "All"

selected_artist = st.selectbox(
    "🎤 Recommended Artists",
    ["All"] + artist_list,
    key="artist_filter",
    on_change=on_artist_change,
    help="Populated from the top 25 songs matching your sliders",
)

# ──────────────────────────────────────────────
# Build the display list (top 5)
# ──────────────────────────────────────────────
if selected_artist != "All":
    display_songs = (
        df[df["artists"] == selected_artist]
        .nlargest(5, "match_score")
        .reset_index(drop=True)
    )
else:
    display_songs = top25.head(5).reset_index(drop=True)

st.markdown("---")

if display_songs.empty:
    st.info("No matching songs for this artist. Try adjusting your sliders or selecting a different artist.")
    st.stop()

# Helpers for labels
song_labels = [
    f"{row['track_name']}  —  {row['artists']}"
    for _, row in display_songs.iterrows()
]
song_ids = display_songs["track_id"].tolist()

# ──────────────────────────────────────────────
# Two-column layout: Bar chart ↔ Radar + Player
# ──────────────────────────────────────────────
col_left, col_right = st.columns([1, 1], gap="large")

# ── LEFT COLUMN: Bar chart + Song selector ────
with col_left:
    st.markdown("#### 📊 Top Matching Songs")
    st.caption("Click a bar **or** use the dropdown below to explore a song →")

    # Reverse so rank-1 is at top of horizontal bar chart
    chart_df = display_songs.iloc[::-1].reset_index(drop=True)
    bar_labels = [
        (n[:32] + "…") if len(n) > 32 else n
        for n in chart_df["track_name"]
    ]

    fig_bar = go.Figure(
        go.Bar(
            x=chart_df["match_score"],
            y=bar_labels,
            orientation="h",
            marker_color="#1DB954",
            text=[f"{s}%" for s in chart_df["match_score"]],
            textposition="outside",
            textfont=dict(color="#ffffff", size=13),
            hovertemplate="%{y}<br>Match: %{x}%<extra></extra>",
        )
    )
    fig_bar.update_layout(
        xaxis=dict(title="Match %", range=[0, 108],
                   color="#b3b3b3", gridcolor="#282828"),
        yaxis=dict(color="#ffffff", tickfont=dict(size=12)),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#181818",
        margin=dict(l=10, r=50, t=10, b=40),
        height=300,
        dragmode=False,
    )

    event = st.plotly_chart(
        fig_bar,
        on_select="rerun",
        key="song_chart",
        use_container_width=True,
    )

    # ── Handle chart bar click ──
    try:
        if event.selection.points:
            chart_idx = event.selection.points[0]["point_index"]
            # chart_df is reversed → map back to display_songs index
            original_idx = len(display_songs) - 1 - chart_idx
            clicked_label = song_labels[original_idx]
            # Only rerun if this is a NEW selection
            if clicked_label != st.session_state.get("song_picker"):
                st.session_state["song_picker"] = clicked_label
                st.rerun()
    except (AttributeError, TypeError, IndexError, KeyError):
        pass

    # ── Song selector dropdown (reliable backup) ──
    st.markdown("**🎵 Select a track:**")
    selected_song_label = st.selectbox(
        "Pick a song",
        song_labels,
        key="song_picker",
        on_change=on_song_pick,
        label_visibility="collapsed",
    )

    # Determine which track is selected
    sel_idx = song_labels.index(selected_song_label)
    selected_track_id = song_ids[sel_idx]

# ── RIGHT COLUMN: Radar chart + Spotify player ──
with col_right:
    song = df[df["track_id"] == selected_track_id].iloc[0]

    st.markdown(f"#### 🎯 {song['track_name']}")
    st.caption(f"by {song['artists']}  ·  {song['track_genre']}  ·  "
               f"Popularity {song['popularity']}")

    # ── Radar chart: Your Settings vs Song Profile ──
    categories = ["Energy", "Danceability", "Valence", "Acousticness", "Liveness"]
    user_values = [e_norm, d_norm, v_norm, 0.5, 0.5]
    song_values = [
        song["energy"], song["danceability"], song["valence"],
        song["acousticness"], song["liveness"],
    ]

    fig_radar = go.Figure()
    fig_radar.add_trace(go.Scatterpolar(
        r=user_values + [user_values[0]],
        theta=categories + [categories[0]],
        fill="toself",
        name="Your Settings",
        line=dict(color="#1DB954", width=2),
        fillcolor="rgba(29,185,84,0.2)",
    ))
    fig_radar.add_trace(go.Scatterpolar(
        r=song_values + [song_values[0]],
        theta=categories + [categories[0]],
        fill="toself",
        name="Song Profile",
        line=dict(color="#ff6b6b", width=2),
        fillcolor="rgba(255,107,107,0.12)",
    ))
    fig_radar.update_layout(
        polar=dict(
            bgcolor="#181818",
            radialaxis=dict(visible=True, range=[0, 1],
                            showticklabels=False, gridcolor="#333"),
            angularaxis=dict(gridcolor="#333", color="#ffffff"),
        ),
        showlegend=True,
        legend=dict(font=dict(color="#fff", size=12),
                    bgcolor="rgba(0,0,0,0)",
                    orientation="h", yanchor="bottom", y=-0.15, x=0.5, xanchor="center"),
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=50, r=50, t=20, b=40),
        height=310,
    )
    st.plotly_chart(fig_radar, use_container_width=True)

    # ── Embedded Spotify player ──
    embed_url = (
        f"https://open.spotify.com/embed/track/{song['track_id']}"
        f"?utm_source=generator&theme=0"
    )
    st.markdown(
        f'<iframe style="border-radius:12px; border:none;" '
        f'src="{embed_url}" width="100%" height="152" '
        f'allow="autoplay; clipboard-write; encrypted-media; '
        f'fullscreen; picture-in-picture" loading="lazy"></iframe>',
        unsafe_allow_html=True,
    )
