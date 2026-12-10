import streamlit as st
import streamlit.components.v1 as components
import pandas as pd

# ==============================================================================
# 1. KONFIGURASI HALAMAN
# ==============================================================================
st.set_page_config(
    page_title="NIBC 2026",
    page_icon="🏀",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ==============================================================================
# 2. PANEL KONTROL PANITIA (EDIT BAGIAN INI DI GITHUB SAAT HARI H)
# ==============================================================================

# --- A. STATUS LAPANGAN / FORCE MAJEURE ---
# Pilihan STATUS_LAPANGAN: "NORMAL" atau "DELAY"
STATUS_LAPANGAN = "NORMAL"
PESAN_DELAY = "⚠️ INFO LAPANGAN: Pertandingan ditunda sementara karena hujan. Mohon seluruh tim & panitia standby menunggu informasi lanjutan."

# --- B. DATA KATEGORI PUTRI (3 TIM -> 3 GAME GRUP + SEMIFINAL + FINAL = 5 GAME) ---
DATA_PI = {
    "TIM_1": "Tim Putri A",
    "TIM_2": "Tim Putri B",
    "TIM_3": "Tim Putri C",

    # Penyisihan Grup (3 Game) -> Isi [0, 0] jika belum main
    "G1": [0, 0],  # TIM_1 vs TIM_2
    "G2": [0, 0],  # TIM_1 vs TIM_3
    "G3": [0, 0],  # TIM_2 vs TIM_3

    # Babak Lanjutan (2 Game)
    "SF": [0, 0],     # Game 4 (Semifinal): Rank 2 Grup vs Rank 3 Grup
    "FINAL": [0, 0],  # Game 5 (Grand Final): Rank 1 Grup vs Pemenang Game 4
}

# --- C. DATA KATEGORI PUTRA (6 TIM -> 2 GRUP @3 TIM + SEMIFINAL + FINAL) ---
DATA_PA = {
    # 3 Tim Grup A
    "A1": "Tim Putra A1",
    "A2": "Tim Putra A2",
    "A3": "Tim Putra A3",

    # 3 Tim Grup B
    "B1": "Tim Putra B1",
    "B2": "Tim Putra B2",
    "B3": "Tim Putra B3",

    # Penyisihan Grup A (3 Game)
    "GA1": [0, 0],  # A1 vs A2
    "GA2": [0, 0],  # A1 vs A3
    "GA3": [0, 0],  # A2 vs A3

    # Penyisihan Grup B (3 Game)
    "GB1": [0, 0],  # B1 vs B2
    "GB2": [0, 0],  # B1 vs B3
    "GB3": [0, 0],  # B2 vs B3

    # Babak Knockout
    "SF1": [0, 0],    # Semifinal 1: Juara Grup A vs Runner-up Grup B
    "SF2": [0, 0],    # Semifinal 2: Juara Grup B vs Runner-up Grup A
    "FINAL": [0, 0],  # Grand Final: Win SF1 vs Win SF2
}

# ==============================================================================
# 3. KONFIGURASI LINK GOOGLE SPREADSHEET RUNDOWN
# ==============================================================================
SPREADSHEET_ID = "1n8_ACUbdFqhG__-DxVz442SEkz9ylLgKDMTMvuvfV6M"
GID = "0"

GSHEET_VIEW_URL = f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit?gid={GID}#gid={GID}"
GSHEET_CSV_URL = f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/export?format=csv&gid={GID}"

# ==============================================================================
# 4. STYLING HALAMAN UTAMA
# ==============================================================================
st.markdown("""
<style>
.block-container {
    padding-top: 1.5rem !important;
    padding-bottom: 2rem !important;
}
header[data-testid="stHeader"] {
    background: transparent;
}
[data-testid="collapsedControl"] {
    display: none;
}

/* Styling kartu skor penyisihan agar nama tim & skor terpisah rapi */
.match-card {
    background-color: #1E293B;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 10px 14px;
    color: #F8FAFC;
    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.15);
}
.match-header {
    font-size: 11px;
    font-weight: 700;
    color: #94A3B8;
    margin-bottom: 6px;
    border-bottom: 1px solid #334155;
    padding-bottom: 4px;
    text-transform: uppercase;
}
.team-row {
    display: flex;
    justify-content: space-between;
    padding: 3px 0;
    font-size: 13px;
}
.winner {
    font-weight: bold;
    color: #4ADE80;
}
</style>
""", unsafe_allow_html=True)

# ==============================================================================
# 5. PARSER RUNDOWN DARI GOOGLE SPREADSHEET
# ==============================================================================
@st.cache_data(ttl=15)
def load_rundown_per_hari(csv_url):
    try:
        raw_df = pd.read_csv(csv_url, header=None)
        days_data = {}
        current_day = None
        
        for _, row in raw_df.iterrows():
            vals = [str(x).strip() if pd.notna(x) else "" for x in row.tolist()]
            col_b = vals[1] if len(vals) > 1 else ""
            col_c = vals[2] if len(vals) > 2 else ""
            col_d = vals[3] if len(vals) > 3 else ""
            col_e = vals[4] if len(vals) > 4 else ""

            if col_b.upper().startswith("DAY "):
                current_day = col_b
                days_data[current_day] = []
                continue

            if current_day is None:
                continue
            if col_b.upper() in ["PANITIA", "WAKTU", ""]:
                continue

            days_data[current_day].append({
                "Waktu": col_b,
                "Durasi": col_c,
                "Agenda": col_d if col_d else "-",
                "Keterangan": col_e if col_e else "-"
            })

        return {k: pd.DataFrame(v) for k, v in days_data.items() if len(v) > 0}
    except Exception:
        return {}

# ==============================================================================
# 6. FUNGSI PERHITUNGAN KLASEMEN & RENDER UI
# ==============================================================================
def hitung_klasemen_3_tim(teams, matches):
    """
    teams: list [nama1, nama2, nama3]
    matches: list of tuples [(t1, s1, t2, s2), ...]
    Aturan Poin FIBA: Menang = 2, Kalah = 1, Belum main (0-0) = 0
    """
    stats = {
        t: {"Tim": t, "Main": 0, "M": 0, "K": 0, "PF": 0, "PA": 0, "+/-": 0, "Poin": 0}
        for t in teams
    }
    completed_games = 0

    for t1, s1, t2, s2 in matches:
        if s1 == 0 and s2 == 0:
            continue
        completed_games += 1
        stats[t1]["Main"] += 1
        stats[t2]["Main"] += 1
        stats[t1]["PF"] += s1
        stats[t1]["PA"] += s2
        stats[t2]["PF"] += s2
        stats[t2]["PA"] += s1

        if s1 > s2:
            stats[t1]["M"] += 1
            stats[t1]["Poin"] += 2
            stats[t2]["K"] += 1
            stats[t2]["Poin"] += 1
        elif s2 > s1:
            stats[t2]["M"] += 1
            stats[t2]["Poin"] += 2
            stats[t1]["K"] += 1
            stats[t1]["Poin"] += 1

    for t in teams:
        stats[t]["+/-"] = stats[t]["PF"] - stats[t]["PA"]

    df = pd.DataFrame(list(stats.values()))
    df = df.sort_values(by=["Poin", "+/-", "PF"], ascending=[False, False, False]).reset_index(drop=True)
    df.insert(0, "Pos", [1, 2, 3])
    is_finished = (completed_games == len(matches))
    return df, is_finished

def match_card_html(title, t1, s1, t2, s2):
    w1 = "winner" if s1 > s2 else ""
    w2 = "winner" if s2 > s1 else ""
    return f'<div class="match-card"><div class="match-header">{title}</div><div class="team-row {w1}"><span>{t1}</span><span>{s1}</span></div><div class="team-row {w2}"><span>{t2}</span><span>{s2}</span></div></div>'

def render_knockout_html(cards_col1, gf_title, gf_t1, gf_s1, gf_t2, gf_s2, champion_text, is_single_sf=False):
    w1_gf = "winner" if gf_s1 > gf_s2 else ""
    w2_gf = "winner" if gf_s2 > gf_s1 else ""

    if is_single_sf:
        # Layout Putri: Rank 1 langsung tunggu di Final, Rank 2 vs Rank 3 di Semifinal (Game 4)
        svg_lines = """
        <polyline points="230,175 265,175 265,148 296,148" fill="none" stroke="#F59E0B" stroke-width="2.2" marker-end="url(#arrow-gold)"/>
        """
        left_content = f'<div style="position:absolute; left:10px; top:130px; width:220px; z-index:2;">{cards_col1[0]}</div>'
        canvas_height = 290
        gf_top = 55
    else:
        # Layout Putra: Semifinal 1 & Semifinal 2 -> Grand Final
        svg_lines = """
        <polyline points="230,82 265,82 265,132 296,132" fill="none" stroke="#F59E0B" stroke-width="2.2" marker-end="url(#arrow-gold)"/>
        <polyline points="230,208 265,208 265,168 296,168" fill="none" stroke="#F59E0B" stroke-width="2.2" marker-end="url(#arrow-gold)"/>
        """
        left_content = f"""
        <div style="position:absolute; left:10px; top:38px; width:220px; z-index:2;">{cards_col1[0]}</div>
        <div style="position:absolute; left:10px; top:164px; width:220px; z-index:2;">{cards_col1[1]}</div>
        """
        canvas_height = 290
        gf_top = 65

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
        body {{ background: transparent; color: #F8FAFC; }}
        .scroll-wrap {{ width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; }}
        .canvas {{ position: relative; width: 560px; height: {canvas_height}px; margin: 0 auto; }}
        .match-card {{ background: #1E293B; border: 1px solid #334155; border-radius: 8px; padding: 10px 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.2); }}
        .match-header {{ font-size: 11px; font-weight: 700; color: #94A3B8; margin-bottom: 6px; border-bottom: 1px solid #334155; padding-bottom: 4px; text-transform: uppercase; }}
        .team-row {{ display: flex; justify-content: space-between; padding: 3px 0; font-size: 13px; gap: 8px; }}
        .winner {{ font-weight: bold; color: #4ADE80; }}
        .gf-box {{ position: absolute; left: 300px; top: {gf_top}px; width: 245px; z-index: 2; background: linear-gradient(135deg, #1E293B 0%, #0F172A 100%); border: 2px solid #F59E0B; border-radius: 10px; padding: 14px; box-shadow: 0 10px 15px rgba(245,158,11,0.2); }}
        .champ {{ background: linear-gradient(135deg, #F59E0B 0%, #D97706 100%); color: #FFF; border-radius: 8px; padding: 10px; text-align: center; font-weight: bold; font-size: 13px; margin-top: 10px; }}
    </style>
    </head>
    <body>
        <div class="scroll-wrap">
            <div class="canvas">
                <svg style="position:absolute; top:0; left:0; width:560px; height:{canvas_height}px; z-index:1;" viewBox="0 0 560 {canvas_height}">
                    <defs>
                        <marker id="arrow-gold" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                            <path d="M 0 1 L 10 5 L 0 9 z" fill="#F59E0B"/>
                        </marker>
                    </defs>
                    {svg_lines}
                </svg>
                {left_content}
                <div class="gf-box">
                    <div class="match-header" style="color:#FBBF24;">{gf_title}</div>
                    <div class="team-row {w1_gf}"><span>{gf_t1}</span><span>{gf_s1}</span></div>
                    <div style="text-align:center; font-size:11px; color:#94A3B8; margin:4px 0; font-weight:bold;">VS</div>
                    <div class="team-row {w2_gf}"><span>{gf_t2}</span><span>{gf_s2}</span></div>
                    <div class="champ">👑 {champion_text}</div>
                </div>
            </div>
        </div>
    </body>
    </html>
    """
    components.html(html, height=canvas_height + 10, scrolling=False)

# ==============================================================================
# 7. TAMPILAN UTAMA APLIKASI
# ==============================================================================
st.title("🏀 Nusantara Basketball Internal Competition")
st.caption("Portal Resmi Jadwal Pertandingan, Klasemen Grup & Babak Final")

# Banner Pengumuman Lapangan
if STATUS_LAPANGAN.upper() != "NORMAL":
    st.error(PESAN_DELAY)
else:
    st.success("✅ Kondisi lapangan kondusif. Pertandingan berjalan sesuai jadwal.")

tab_rundown, tab_klasemen = st.tabs(["📅 Rundown Per Hari", "🏆 Klasemen & Babak Final"])

with tab_rundown:
    col_head, col_link = st.columns([3, 1.2])
    with col_head:
        st.subheader("Jadwal Kegiatan & Pertandingan")
    with col_link:
        st.link_button(
            "📄 Buka Spreadsheet Keseluruhan (Day 1–4)",
            GSHEET_VIEW_URL,
            use_container_width=True
        )

    days_dict = load_rundown_per_hari(GSHEET_CSV_URL)

    if days_dict:
        day_names = list(days_dict.keys())
        short_labels = [name.split(",")[0].strip() for name in day_names]
        sub_tabs = st.tabs([f"📌 {lbl}" for lbl in short_labels])

        for idx, day_full_title in enumerate(day_names):
            with sub_tabs[idx]:
                st.markdown(f"**{day_full_title}**")
                st.dataframe(
                    days_dict[day_full_title],
                    use_container_width=True,
                    hide_index=True
                )
    else:
        st.warning("⚠️ Data belum terbaca dari Google Sheets. Pastikan akses Share pada Spreadsheet sudah diatur ke **'Anyone with the link can view'**.")
        st.link_button("Buka Google Spreadsheet", GSHEET_VIEW_URL)

with tab_klasemen:
    sub_pi, sub_pa = st.tabs(["👩 Kategori Putri (3 Tim • 5 Game)", "👨 Kategori Putra (6 Tim • 2 Grup)"])

    # --------------------------------------------------------------------------
    # KATEGORI PUTRI (3 TIM, TOTAL 5 GAME: 3 GRUP + SEMIFINAL + FINAL)
    # --------------------------------------------------------------------------
    with sub_pi:
        pi_teams = [DATA_PI["TIM_1"], DATA_PI["TIM_2"], DATA_PI["TIM_3"]]
        pi_matches = [
            (DATA_PI["TIM_1"], DATA_PI["G1"][0], DATA_PI["TIM_2"], DATA_PI["G1"][1]),
            (DATA_PI["TIM_1"], DATA_PI["G2"][0], DATA_PI["TIM_3"], DATA_PI["G2"][1]),
            (DATA_PI["TIM_2"], DATA_PI["G3"][0], DATA_PI["TIM_3"], DATA_PI["G3"][1]),
        ]
        df_pi, pi_done = hitung_klasemen_3_tim(pi_teams, pi_matches)

        col_k, col_h = st.columns([1.4, 1])
        with col_k:
            st.markdown("#### 📊 Klasemen Penyisihan Putri")
            st.dataframe(df_pi, use_container_width=True, hide_index=True)
            st.caption("Keterangan: **M** = Menang (2 poin), **K** = Kalah (1 poin), **PF** = Poin Masuk, **PA** = Poin Kemasukan.")

        with col_h:
            st.markdown("#### 📋 Hasil Penyisihan (Game 1–3)")
            st.markdown(
                match_card_html("GAME 1 (GRUP)", DATA_PI["TIM_1"], DATA_PI["G1"][0], DATA_PI["TIM_2"], DATA_PI["G1"][1]) + "<br>" +
                match_card_html("GAME 2 (GRUP)", DATA_PI["TIM_1"], DATA_PI["G2"][0], DATA_PI["TIM_3"], DATA_PI["G2"][1]) + "<br>" +
                match_card_html("GAME 3 (GRUP)", DATA_PI["TIM_2"], DATA_PI["G3"][0], DATA_PI["TIM_3"], DATA_PI["G3"][1]),
                unsafe_allow_html=True
            )

        st.divider()
        st.markdown("#### 🏆 Babak Playoff Putri (Game 4 & Game 5)")

        r1_pi = df_pi.loc[0, "Tim"] if pi_done else "Peringkat 1 Grup"
        r2_pi = df_pi.loc[1, "Tim"] if pi_done else "Peringkat 2 Grup"
        r3_pi = df_pi.loc[2, "Tim"] if pi_done else "Peringkat 3 Grup"

        # Game 4: Semifinal (Rank 2 vs Rank 3)
        sf_s1, sf_s2 = DATA_PI["SF"]
        if sf_s1 > sf_s2:
            win_sf_pi = r2_pi
        elif sf_s2 > sf_s1:
            win_sf_pi = r3_pi
        else:
            win_sf_pi = "Pemenang Game 4"

        # Game 5: Grand Final (Rank 1 vs Pemenang Game 4)
        gf_s1, gf_s2 = DATA_PI["FINAL"]
        if gf_s1 > gf_s2:
            champ_pi = r1_pi
        elif gf_s2 > gf_s1:
            champ_pi = win_sf_pi
        else:
            champ_pi = "Menunggu Hasil Game 5"

        card_g4 = match_card_html("GAME 4 • SEMIFINAL (RANK 2 VS RANK 3)", r2_pi, sf_s1, r3_pi, sf_s2)
        render_knockout_html(
            cards_col1=[card_g4],
            gf_title="🏆 GAME 5 • GRAND FINAL PUTRI",
            gf_t1=r1_pi, gf_s1=gf_s1,
            gf_t2=win_sf_pi, gf_s2=gf_s2,
            champion_text=champ_pi,
            is_single_sf=True
        )

    # --------------------------------------------------------------------------
    # KATEGORI PUTRA (6 TIM: GRUP A & GRUP B -> SEMIFINAL SILANG -> FINAL)
    # --------------------------------------------------------------------------
    with sub_pa:
        ga_teams = [DATA_PA["A1"], DATA_PA["A2"], DATA_PA["A3"]]
        ga_matches = [
            (DATA_PA["A1"], DATA_PA["GA1"][0], DATA_PA["A2"], DATA_PA["GA1"][1]),
            (DATA_PA["A1"], DATA_PA["GA2"][0], DATA_PA["A3"], DATA_PA["GA2"][1]),
            (DATA_PA["A2"], DATA_PA["GA3"][0], DATA_PA["A3"], DATA_PA["GA3"][1]),
        ]
        df_ga, ga_done = hitung_klasemen_3_tim(ga_teams, ga_matches)

        gb_teams = [DATA_PA["B1"], DATA_PA["B2"], DATA_PA["B3"]]
        gb_matches = [
            (DATA_PA["B1"], DATA_PA["GB1"][0], DATA_PA["B2"], DATA_PA["GB1"][1]),
            (DATA_PA["B1"], DATA_PA["GB2"][0], DATA_PA["B3"], DATA_PA["GB2"][1]),
            (DATA_PA["B2"], DATA_PA["GB3"][0], DATA_PA["B3"], DATA_PA["GB3"][1]),
        ]
        df_gb, gb_done = hitung_klasemen_3_tim(gb_teams, gb_matches)

        col_ga, col_gb = st.columns(2)
        with col_ga:
            st.markdown("#### 📊 Klasemen Grup A")
            st.dataframe(df_ga, use_container_width=True, hide_index=True)
            with st.expander("Lihat Skor Pertandingan Grup A", expanded=True):
                st.markdown(
                    match_card_html("GRUP A • GAME 1", DATA_PA["A1"], DATA_PA["GA1"][0], DATA_PA["A2"], DATA_PA["GA1"][1]) + "<br>" +
                    match_card_html("GRUP A • GAME 2", DATA_PA["A1"], DATA_PA["GA2"][0], DATA_PA["A3"], DATA_PA["GA2"][1]) + "<br>" +
                    match_card_html("GRUP A • GAME 3", DATA_PA["A2"], DATA_PA["GA3"][0], DATA_PA["A3"], DATA_PA["GA3"][1]),
                    unsafe_allow_html=True
                )

        with col_gb:
            st.markdown("#### 📊 Klasemen Grup B")
            st.dataframe(df_gb, use_container_width=True, hide_index=True)
            with st.expander("Lihat Skor Pertandingan Grup B", expanded=True):
                st.markdown(
                    match_card_html("GRUP B • GAME 1", DATA_PA["B1"], DATA_PA["GB1"][0], DATA_PA["B2"], DATA_PA["GB1"][1]) + "<br>" +
                    match_card_html("GRUP B • GAME 2", DATA_PA["B1"], DATA_PA["GB2"][0], DATA_PA["B3"], DATA_PA["GB2"][1]) + "<br>" +
                    match_card_html("GRUP B • GAME 3", DATA_PA["B2"], DATA_PA["GB3"][0], DATA_PA["B3"], DATA_PA["GB3"][1]),
                    unsafe_allow_html=True
                )

        st.divider()
        st.markdown("#### 🏆 Babak Semifinal & Grand Final Putra")

        juara_a = df_ga.loc[0, "Tim"] if ga_done else "Juara Grup A"
        runner_a = df_ga.loc[1, "Tim"] if ga_done else "Runner-up Grup A"
        juara_b = df_gb.loc[0, "Tim"] if gb_done else "Juara Grup B"
        runner_b = df_gb.loc[1, "Tim"] if gb_done else "Runner-up Grup B"

        # Semifinal 1: Juara Grup A vs Runner-up Grup B
        sf1_s1, sf1_s2 = DATA_PA["SF1"]
        if sf1_s1 > sf1_s2:
            win_sf1 = juara_a
        elif sf1_s2 > sf1_s1:
            win_sf1 = runner_b
        else:
            win_sf1 = "Win Semifinal 1"

        # Semifinal 2: Juara Grup B vs Runner-up Grup A
        sf2_s1, sf2_s2 = DATA_PA["SF2"]
        if sf2_s1 > sf2_s2:
            win_sf2 = juara_b
        elif sf2_s2 > sf2_s1:
            win_sf2 = runner_a
        else:
            win_sf2 = "Win Semifinal 2"

        # Grand Final Putra
        gfa_s1, gfa_s2 = DATA_PA["FINAL"]
        if gfa_s1 > gfa_s2:
            champ_pa = win_sf1
        elif gfa_s2 > gfa_s1:
            champ_pa = win_sf2
        else:
            champ_pa = "Menunggu Hasil Grand Final"

        card_sf1 = match_card_html("SEMIFINAL 1 (JUARA A VS RUNNER-UP B)", juara_a, sf1_s1, runner_b, sf1_s2)
        card_sf2 = match_card_html("SEMIFINAL 2 (JUARA B VS RUNNER-UP A)", juara_b, sf2_s1, runner_a, sf2_s2)

        render_knockout_html(
            cards_col1=[card_sf1, card_sf2],
            gf_title="🏆 GRAND FINAL PUTRA",
            gf_t1=win_sf1, gf_s1=gfa_s1,
            gf_t2=win_sf2, gf_s2=gfa_s2,
            champion_text=champ_pa,
            is_single_sf=False
        )
