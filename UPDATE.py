import io
import os
import urllib.request
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# ==============================================================================
# 1. KONFIGURASI HALAMAN
# ==============================================================================
st.set_page_config(
    page_title="NIBC 2026 · Nusantara Internal Basketball Championship",
    page_icon="🏀",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Paksa browser & cache Streamlit pengunjung baru/lama ke Light Mode
components.html(
    """
    <script>
    try {
        const parentDoc = window.parent.document;
        parentDoc.documentElement.style.colorScheme = 'light';
        parentDoc.documentElement.setAttribute('data-theme', 'light');
        for (let i = 0; i < window.parent.localStorage.length; i++) {
            const key = window.parent.localStorage.key(i);
            if (key && key.toLowerCase().includes('theme')) {
                window.parent.localStorage.removeItem(key);
            }
        }
    } catch (e) {}
    </script>
    """,
    height=0,
    width=0
)

# ==============================================================================
# 2. PANEL KONTROL PANITIA (EDIT BAGIAN INI DI GITHUB SAAT HARI H)
# ==============================================================================

# --- A. LINK GOOGLE SPREADSHEET KHUSUS JADWAL PERTANDINGAN ---
SPREADSHEET_ID = "1zqkOQUnx68bJB5MK0AhkqC9upJlHbK2dYdo8dU5XoVs"

# --- B. STATUS LAPANGAN / FORCE MAJEURE ---
# Pilihan STATUS_LAPANGAN: "NORMAL" atau "DELAY"
STATUS_LAPANGAN = "NORMAL"
PESAN_DELAY = "⚠️ INFO LAPANGAN: Pertandingan ditunda sementara karena hujan. Mohon seluruh tim & panitia standby menunggu informasi lanjutan."

# --- C. DATA KATEGORI PUTRI (3 TIM -> 3 GAME GRUP + SEMIFINAL + FINAL = 5 GAME) ---
DATA_PI = {
    "TIM_1": "FEB",
    "TIM_2": "CELSI",
    "TIM_3": "DEF BASKETBALL",

    # Penyisihan Grup sesuai urutan Jadwal (Isi [0, 0] jika belum main)
    "G1": [4, 9],  # Game 1 (PI): FEB vs CELSI
    "G2": [0, 0],  # Game 2 (PI): CELSI vs DEF BASKETBALL
    "G3": [0, 0],  # Game 3 (PI): FEB vs DEF BASKETBALL

    # Babak Lanjutan (2 Game)
    "SF": [0, 0],     # Semifinal PI: Rank 2 Grup vs Rank 3 Grup
    "FINAL": [0, 0],  # Final PI: Rank 1 Grup vs Pemenang Semifinal
}

# --- D. DATA KATEGORI PUTRA (6 TIM -> 2 GRUP @3 TIM + SEMIFINAL + FINAL) ---
DATA_PA = {
    # 3 Tim Grup A
    "A1": "JAYA FIKS",
    "A2": "FTIK",
    "A3": "DFB CLUB",

    # 3 Tim Grup B
    "B1": "ABC DEMONG",
    "B2": "BEM FEB",
    "B3": "TITUT MAYAK",

    # Penyisihan Grup A sesuai urutan Jadwal
    "GA1": [28, 8],  # Game 1 (A | PA): JAYA FIKS vs FTIK
    "GA2": [7, 27],  # Game 2 (A | PA): DFB CLUB vs JAYA FIKS
    "GA3": [0, 0],  # Game 3 (A | PA): DFB CLUB vs FTIK

    # Penyisihan Grup B sesuai urutan Jadwal
    "GB1": [16, 15],  # Game 1 (B | PA): ABC DEMONG vs BEM FEB
    "GB2": [14, 5],  # Game 2 (B | PA): ABC DEMONG vs TITUT MAYAK
    "GB3": [0, 0],  # Game 3 (B | PA): BEM FEB vs TITUT MAYAK

    # Babak Knockout
    "SF1": [0, 0],    # Semifinal 1: Juara Grup A vs Runner-up Grup B
    "SF2": [0, 0],    # Semifinal 2: Juara Grup B vs Runner-up Grup A
    "FINAL": [0, 0],  # Final PA: Win SF1 vs Win SF2
}

GSHEET_CSV_URL = f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/export?format=csv"

# ==============================================================================
# 3. STYLING TEMA NIBC 2026 (LOCK LIGHT GLASSMORPHISM & MOBILE FRIENDLY)
# ==============================================================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@500;600;700;800&display=swap');

:root, html, body {
    color-scheme: light !important;
    --ink: #14213D;
    --mut: #55607A;
    --bl: #1E3A8A;
    --bl2: #1D4ED8;
    --ye: #FACC15;
    --glass: rgba(255, 255, 255, 0.78);
    --gl: rgba(255, 255, 255, 0.90);
    --line: rgba(30, 58, 138, 0.14);
}

[data-testid="stAppViewContainer"], .stApp, [data-testid="stMain"] {
    color-scheme: light !important;
    background:
        radial-gradient(42rem 30rem at 8% 0%, #CFE0FF 0%, transparent 60%),
        radial-gradient(36rem 28rem at 95% 12%, #FFF0A8 0%, transparent 60%),
        radial-gradient(42rem 30rem at 60% 100%, #DCE7FF 0%, transparent 60%),
        #F7F9FF !important;
    background-attachment: fixed !important;
    color: #14213D !important;
}

/* Terapkan Montserrat hanya ke teks umum, JANGAN timpa font ikon bawaan Streamlit */
html, body, .stApp, p, label, h1, h2, h3, h4, button, input, td, th {
    font-family: 'Montserrat', 'Segoe UI', sans-serif !important;
}
[data-testid="stIconMaterial"], .material-symbols-rounded, .material-icons {
    font-family: 'Material Symbols Rounded', 'Material Icons' !important;
}

/* Beri jarak atas yang cukup & latar blur pada header agar tombol Share tidak menimpa konten di HP */
.block-container {
    padding-top: 3.6rem !important;
    padding-bottom: 2.5rem !important;
    max-width: 1120px !important;
}

header[data-testid="stHeader"] {
    background: rgba(247, 249, 255, 0.85) !important;
    backdrop-filter: blur(10px) !important;
    -webkit-backdrop-filter: blur(10px) !important;
}

[data-testid="collapsedControl"] {
    display: none;
}

.nibc-hero {
    background: var(--glass);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border: 1px solid var(--gl);
    border-radius: 20px;
    padding: 24px 28px;
    margin-bottom: 16px;
    box-shadow: 0 12px 35px rgba(30, 58, 138, 0.08);
}
.nibc-title {
    margin: 0;
    font-size: 32px;
    font-weight: 800;
    color: #1E3A8A !important;
    line-height: 1.15;
    letter-spacing: -0.5px;
}
.nibc-bar {
    width: 68px;
    height: 6px;
    border-radius: 6px;
    background: #FACC15;
    margin: 10px 0 10px 0;
}
.nibc-sub {
    color: #55607A !important;
    font-size: 14px;
    font-weight: 600;
    margin: 0;
}

h1, h2, h3, h4 {
    color: #1E3A8A !important;
    font-weight: 800 !important;
}

[data-testid="stCaptionContainer"], .stCaption {
    color: #55607A !important;
}

[data-testid="stAlert"] {
    background-color: rgba(239, 246, 255, 0.92) !important;
    color: #1E3A8A !important;
    border: 1px solid rgba(29, 78, 216, 0.2) !important;
    border-radius: 14px !important;
}
[data-testid="stAlert"] p {
    color: #1E3A8A !important;
    font-weight: 600 !important;
}

.stTabs [data-baseweb="tab-list"] {
    background: rgba(30, 58, 138, 0.08) !important;
    border-radius: 999px;
    padding: 4px;
    gap: 4px;
    border: none !important;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 999px !important;
    padding: 8px 18px !important;
    font-weight: 700 !important;
    font-size: 13px !important;
    color: #55607A !important;
    background: transparent !important;
    border: none !important;
}
.stTabs [aria-selected="true"] {
    background: #FFFFFF !important;
    color: #1E3A8A !important;
    box-shadow: 0 2px 10px rgba(30, 58, 138, 0.14) !important;
}
.stTabs [data-baseweb="tab-highlight"] {
    display: none !important;
}

[data-testid="stExpander"] {
    background: rgba(255, 255, 255, 0.82) !important;
    border: 1px solid rgba(30, 58, 138, 0.12) !important;
    border-radius: 16px !important;
    box-shadow: 0 6px 20px rgba(30, 58, 138, 0.05) !important;
}
[data-testid="stExpander"] summary p {
    color: #1E3A8A !important;
    font-weight: 700 !important;
}

/* Styling tombol download PNG */
[data-testid="stDownloadButton"] button {
    background-color: #1D4ED8 !important;
    color: #FFFFFF !important;
    border-radius: 999px !important;
    font-weight: 700 !important;
    font-size: 13px !important;
    border: none !important;
    padding: 6px 16px !important;
    box-shadow: 0 4px 12px rgba(29, 78, 216, 0.22) !important;
}
[data-testid="stDownloadButton"] button span,
[data-testid="stDownloadButton"] button p {
    color: #FFFFFF !important;
}
[data-testid="stDownloadButton"] button:hover {
    background-color: #1E3A8A !important;
}

.match-card {
    background: rgba(255, 255, 255, 0.95);
    border: 1px solid rgba(30, 58, 138, 0.14);
    border-left: 4px solid #1D4ED8;
    border-radius: 12px;
    padding: 10px 14px;
    color: #14213D !important;
    box-shadow: 0 4px 14px rgba(30, 58, 138, 0.06);
}
.match-card.putri {
    border-left: 4px solid #FACC15;
}
.match-header {
    font-size: 11px;
    font-weight: 700;
    color: #55607A !important;
    margin-bottom: 6px;
    border-bottom: 1px solid rgba(30, 58, 138, 0.10);
    padding-bottom: 4px;
    text-transform: uppercase;
    letter-spacing: 0.4px;
}
.team-row {
    display: flex;
    justify-content: space-between;
    padding: 3px 0;
    font-size: 13px;
    font-weight: 600;
    color: #14213D !important;
}
.team-score {
    font-weight: 800;
    color: #1D4ED8 !important;
}
.winner {
    font-weight: 800;
    color: #1E3A8A !important;
}
</style>
""", unsafe_allow_html=True)

# ==============================================================================
# 4. PARSER JADWAL PERTANDINGAN DARI GOOGLE SPREADSHEET
# ==============================================================================
@st.cache_data(ttl=15)
def load_jadwal_pertandingan(csv_url):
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
            if col_b.upper() in ["PANITIA", "WAKTU", ""] or col_b.upper().startswith("P="):
                continue

            days_data[current_day].append({
                "Waktu": col_b,
                "Durasi": col_c,
                "Agenda": col_d if col_d else "-",
                "Keterangan": col_e if col_e else "-"
            })

        return {k: pd.DataFrame(v) for k, v in days_data.items() if len(v) > 0}, None
    except Exception as e:
        return {}, str(e)

# ==============================================================================
# 5. FUNGSI PERHITUNGAN KLASEMEN, EXPORT GAMBAR PNG HD & RENDER UI
# ==============================================================================
def hitung_klasemen_3_tim(teams, matches):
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

@st.cache_resource
def get_montserrat_fonts():
    """Mengunduh font Montserrat asli sekali saja agar tipografi gambar tajam & modern"""
    os.makedirs("/tmp/nibc_fonts", exist_ok=True)
    font_urls = {
        "bold": (
            "/tmp/nibc_fonts/Montserrat-Bold.ttf",
            "https://github.com/JulietaUla/Montserrat/raw/master/fonts/ttf/Montserrat-Bold.ttf"
        ),
        "extrabold": (
            "/tmp/nibc_fonts/Montserrat-ExtraBold.ttf",
            "https://github.com/JulietaUla/Montserrat/raw/master/fonts/ttf/Montserrat-ExtraBold.ttf"
        ),
        "medium": (
            "/tmp/nibc_fonts/Montserrat-Medium.ttf",
            "https://github.com/JulietaUla/Montserrat/raw/master/fonts/ttf/Montserrat-Medium.ttf"
        ),
    }
    paths = {}
    for key, (local_path, url) in font_urls.items():
        if not os.path.exists(local_path):
            try:
                urllib.request.urlretrieve(url, local_path)
            except Exception:
                pass
        if os.path.exists(local_path) and os.path.getsize(local_path) > 10000:
            paths[key] = local_path
        else:
            fallback_b = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
            fallback_r = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
            paths[key] = fallback_b if key in ["bold", "extrabold"] else fallback_r
    return paths

def buat_gambar_klasemen(df, judul, mode="putra"):
    """Membuat gambar PNG 2x Retina Anti-Aliased bergaya NIBC 2026"""
    S = 2
    fonts = get_montserrat_fonts()

    f_badge_top = ImageFont.truetype(fonts["extrabold"], 12 * S)
    f_title = ImageFont.truetype(fonts["extrabold"], 30 * S)
    f_sub = ImageFont.truetype(fonts["medium"], 14 * S)
    f_th = ImageFont.truetype(fonts["bold"], 13 * S)
    f_team = ImageFont.truetype(fonts["extrabold"], 17 * S)
    f_num = ImageFont.truetype(fonts["medium"], 16 * S)
    f_num_b = ImageFont.truetype(fonts["bold"], 16 * S)
    f_poin = ImageFont.truetype(fonts["extrabold"], 17 * S)
    f_foot = ImageFont.truetype(fonts["medium"], 13 * S)

    W = 1040 * S
    outer_pad = 36 * S
    inner_pad = 40 * S
    header_h = 128 * S
    th_h = 46 * S
    row_h = 64 * S
    footer_h = 56 * S
    H = (outer_pad * 2) + (inner_pad * 2) + header_h + th_h + (len(df) * row_h) + footer_h

    # 1. Latar Belakang Gradasi Lembut Biru & Kuning khas NIBC 2026
    bg = Image.new("RGBA", (W, H), (244, 247, 255, 255))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    gdraw.ellipse([-120 * S, -140 * S, 460 * S, 360 * S], fill=(195, 218, 255, 190))
    gdraw.ellipse([W - 440 * S, -100 * S, W + 140 * S, 380 * S], fill=(254, 240, 165, 180))
    gdraw.ellipse([260 * S, H - 260 * S, 820 * S, H + 160 * S], fill=(212, 227, 255, 170))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=75 * S))
    bg = Image.alpha_composite(bg, glow)

    # 2. Efek Bayangan (Soft Drop Shadow) di bawah Kartu Utama
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    card_rect = [outer_pad, outer_pad, W - outer_pad, H - outer_pad]
    sdraw.rounded_rectangle(
        [card_rect[0], card_rect[1] + 10 * S, card_rect[2], card_rect[3] + 10 * S],
        radius=26 * S,
        fill=(30, 58, 138, 34)
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=18 * S))
    bg = Image.alpha_composite(bg, shadow)

    # 3. Kartu Utama Putih Bersih
    card_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(card_layer)
    draw.rounded_rectangle(
        card_rect,
        radius=26 * S,
        fill=(255, 255, 255, 248),
        outline=(219, 228, 248, 255),
        width=2 * S
    )

    x0 = outer_pad + inner_pad
    y0 = outer_pad + inner_pad

    # Pill Tag "OFFICIAL STANDINGS"
    pill_w = 185 * S
    pill_h = 26 * S
    draw.rounded_rectangle([x0, y0, x0 + pill_w, y0 + pill_h], radius=13 * S, fill=(239, 246, 255, 255))
    draw.text((x0 + 14 * S, y0 + 6 * S), "OFFICIAL STANDINGS", fill=(29, 78, 216, 255), font=f_badge_top)

    # Judul Utama & Aksen Garis Kuning
    draw.text((x0, y0 + 36 * S), judul.upper(), fill=(30, 58, 138, 255), font=f_title)
    draw.rounded_rectangle([x0, y0 + 78 * S, x0 + 68 * S, y0 + 85 * S], radius=4 * S, fill=(250, 204, 21, 255))
    draw.text((x0, y0 + 95 * S), "NIBC 2026 · Nusantara Internal Basketball Championship · UNP Kediri", fill=(85, 96, 122, 255), font=f_sub)

    # 4. Header Tabel (Biru Navy Modern)
    tx = x0
    ty = y0 + header_h
    tw = W - (x0 * 2)
    col_widths = [72 * S, 240 * S, 76 * S, 68 * S, 68 * S, 84 * S, 84 * S, 86 * S, 98 * S]
    headers = ["POS", "TIM", "MAIN", "M", "K", "PF", "PA", "+/-", "POIN"]

    draw.rounded_rectangle([tx, ty, tx + tw, ty + th_h], radius=14 * S, fill=(30, 58, 138, 255))
    cx = tx
    for idx, h_text in enumerate(headers):
        cw = col_widths[idx]
        if idx == 1:
            draw.text((cx + 16 * S, ty + 15 * S), h_text, fill=(255, 255, 255, 255), font=f_th)
        else:
            bbox = draw.textbbox((0, 0), h_text, font=f_th)
            text_w = bbox[2] - bbox[0]
            draw.text((cx + (cw - text_w) / 2, ty + 15 * S), h_text, fill=(255, 255, 255, 255), font=f_th)
        cx += cw

    # 5. Baris Data Tim
    for r_idx, row in df.iterrows():
        ry = ty + th_h + (8 * S) + (r_idx * row_h)
        box_h = row_h - (8 * S)
        pos = int(row["Pos"])

        if mode == "putra":
            if pos in [1, 2]:
                row_fill = (254, 249, 195, 255)
                row_outline = (250, 204, 21, 180)
                badge_bg = (250, 204, 21, 255)
                badge_fg = (20, 33, 61, 255)
            else:
                row_fill = (248, 250, 252, 255)
                row_outline = (226, 232, 240, 255)
                badge_bg = (226, 232, 240, 255)
                badge_fg = (71, 85, 105, 255)
        else:
            if pos == 1:
                row_fill = (254, 249, 195, 255)
                row_outline = (250, 204, 21, 180)
                badge_bg = (250, 204, 21, 255)
                badge_fg = (20, 33, 61, 255)
            else:
                row_fill = (239, 246, 255, 255)
                row_outline = (191, 219, 254, 255)
                badge_bg = (29, 78, 216, 255)
                badge_fg = (255, 255, 255, 255)

        draw.rounded_rectangle([tx, ry, tx + tw, ry + box_h], radius=14 * S, fill=row_fill, outline=row_outline, width=1 * S)

        diff_val = int(row["+/-"])
        diff_str = f"+{diff_val}" if diff_val > 0 else str(diff_val)
        vals = [
            str(pos),
            str(row["Tim"]),
            str(row["Main"]),
            str(row["M"]),
            str(row["K"]),
            str(row["PF"]),
            str(row["PA"]),
            diff_str,
            str(row["Poin"]),
        ]

        cx = tx
        for c_idx, val in enumerate(vals):
            cw = col_widths[c_idx]
            if c_idx == 0:
                r_rad = 16 * S
                bx = cx + (cw / 2)
                by = ry + (box_h / 2)
                draw.ellipse([bx - r_rad, by - r_rad, bx + r_rad, by + r_rad], fill=badge_bg)
                bbox = draw.textbbox((0, 0), val, font=f_num_b)
                tw_t = bbox[2] - bbox[0]
                th_t = bbox[3] - bbox[1]
                draw.text((bx - tw_t / 2, by - th_t / 2 - 2 * S), val, fill=badge_fg, font=f_num_b)
            elif c_idx == 1:
                draw.text((cx + 16 * S, ry + 18 * S), val, fill=(20, 33, 61, 255), font=f_team)
            elif c_idx == 8:
                pw = 52 * S
                ph = 32 * S
                px = cx + (cw - pw) / 2
                py = ry + (box_h - ph) / 2
                draw.rounded_rectangle([px, py, px + pw, py + ph], radius=10 * S, fill=(29, 78, 216, 255))
                bbox = draw.textbbox((0, 0), val, font=f_poin)
                tw_t = bbox[2] - bbox[0]
                th_t = bbox[3] - bbox[1]
                draw.text((px + (pw - tw_t) / 2, py + (ph - th_t) / 2 - 2 * S), val, fill=(255, 255, 255, 255), font=f_poin)
            else:
                font_use = f_num_b if c_idx == 7 else f_num
                color_use = (22, 163, 74, 255) if (c_idx == 7 and diff_val > 0) else ((220, 38, 38, 255) if (c_idx == 7 and diff_val < 0) else (30, 41, 59, 255))
                bbox = draw.textbbox((0, 0), val, font=font_use)
                tw_t = bbox[2] - bbox[0]
                draw.text((cx + (cw - tw_t) / 2, ry + 19 * S), val, fill=color_use, font=font_use)
            cx += cw

    # 6. Keterangan Legenda di Bagian Bawah
    foot_y = ty + th_h + (len(df) * row_h) + 22 * S
    if mode == "putra":
        dot_color = (250, 204, 21, 255)
        leg_text = "Kuning: Lolos Semifinal   |   Poin FIBA: Menang = 2, Kalah = 1, WO = 0"
    else:
        dot_color = (250, 204, 21, 255)
        leg_text = "Kuning: Langsung Final   |   Biru: Semifinal   |   Poin FIBA: Menang = 2, Kalah = 1"

    draw.ellipse([x0, foot_y + 3 * S, x0 + 12 * S, foot_y + 15 * S], fill=dot_color, outline=(202, 138, 4, 255), width=1 * S)
    draw.text((x0 + 20 * S, foot_y), leg_text, fill=(85, 96, 122, 255), font=f_foot)

    final_rgba = Image.alpha_composite(bg, card_layer).convert("RGB")
    final_img = final_rgba.resize((1300, int(H * (1300 / W))), Image.Resampling.LANCZOS)

    buf = io.BytesIO()
    final_img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()

def style_klasemen_table(df, mode="putra"):
    def highlight_rows(row):
        if mode == "putra":
            if row["Pos"] in [1, 2]:
                return ["background-color: rgba(250, 204, 21, 0.24); color: #14213D; font-weight: 700;"] * len(row)
        else:
            if row["Pos"] == 1:
                return ["background-color: rgba(250, 204, 21, 0.26); color: #14213D; font-weight: 700;"] * len(row)
            else:
                return ["background-color: rgba(29, 78, 216, 0.10); color: #14213D; font-weight: 600;"] * len(row)
        return ["background-color: #FFFFFF; color: #14213D;"] * len(row)

    return df.style.apply(highlight_rows, axis=1)

def match_card_html(title, t1, s1, t2, s2, is_putri=False):
    w1 = "winner" if s1 > s2 else ""
    w2 = "winner" if s2 > s1 else ""
    extra_cls = "putri" if is_putri else ""
    return (
        f'<div class="match-card {extra_cls}">'
        f'<div class="match-header">{title}</div>'
        f'<div class="team-row {w1}"><span>{t1}</span><span class="team-score">{s1}</span></div>'
        f'<div class="team-row {w2}"><span>{t2}</span><span class="team-score">{s2}</span></div>'
        f'</div>'
    )

def render_knockout_html(cards_col1, gf_title, gf_t1, gf_s1, gf_t2, gf_s2, champion_text, is_single_sf=False):
    w1_gf = "winner" if gf_s1 > gf_s2 else ""
    w2_gf = "winner" if gf_s2 > gf_s1 else ""

    if is_single_sf:
        svg_lines = """
        <polyline points="230,175 265,175 265,148 296,148" fill="none" stroke="#1D4ED8" stroke-width="2.2" marker-end="url(#arrow-blue)"/>
        """
        left_content = f'<div style="position:absolute; left:10px; top:130px; width:220px; z-index:2;">{cards_col1[0]}</div>'
        canvas_height = 295
        gf_top = 55
    else:
        svg_lines = """
        <polyline points="230,82 265,82 265,132 296,132" fill="none" stroke="#1D4ED8" stroke-width="2.2" marker-end="url(#arrow-blue)"/>
        <polyline points="230,208 265,208 265,168 296,168" fill="none" stroke="#1D4ED8" stroke-width="2.2" marker-end="url(#arrow-blue)"/>
        """
        left_content = f"""
        <div style="position:absolute; left:10px; top:38px; width:220px; z-index:2;">{cards_col1[0]}</div>
        <div style="position:absolute; left:10px; top:164px; width:220px; z-index:2;">{cards_col1[1]}</div>
        """
        canvas_height = 295
        gf_top = 62

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@600;700;800&display=swap" rel="stylesheet">
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Montserrat', -apple-system, BlinkMacSystemFont, sans-serif; }}
        body {{ background: transparent; color: #14213D; }}
        .scroll-wrap {{ width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; padding: 6px 0; }}
        .canvas {{
            position: relative;
            width: 565px;
            height: {canvas_height}px;
            margin: 0 auto;
            background: rgba(255, 255, 255, 0.65);
            border: 1px solid rgba(30, 58, 138, 0.12);
            border-radius: 18px;
        }}
        .match-card {{
            background: #FFFFFF;
            border: 1px solid rgba(30, 58, 138, 0.14);
            border-radius: 12px;
            padding: 10px 12px;
            box-shadow: 0 4px 14px rgba(30, 58, 138, 0.07);
        }}
        .match-header {{
            font-size: 10.5px;
            font-weight: 700;
            color: #55607A;
            margin-bottom: 5px;
            border-bottom: 1px solid rgba(30, 58, 138, 0.10);
            padding-bottom: 4px;
            text-transform: uppercase;
        }}
        .team-row {{
            display: flex;
            justify-content: space-between;
            padding: 3px 0;
            font-size: 13px;
            font-weight: 700;
            color: #14213D;
            gap: 8px;
        }}
        .team-score {{
            color: #1D4ED8;
            font-weight: 800;
        }}
        .winner {{
            color: #1E3A8A;
        }}
        .gf-box {{
            position: absolute;
            left: 300px;
            top: {gf_top}px;
            width: 250px;
            z-index: 2;
            background: #FFFBEA;
            border: 2px solid #E8C33A;
            border-radius: 14px;
            padding: 14px;
            box-shadow: 0 8px 22px rgba(232, 195, 58, 0.22);
        }}
        .champ {{
            background: #1D4ED8;
            color: #FFFFFF;
            border-radius: 10px;
            padding: 10px;
            text-align: center;
            font-weight: 800;
            font-size: 13px;
            margin-top: 10px;
            box-shadow: 0 4px 12px rgba(29, 78, 216, 0.25);
        }}
    </style>
    </head>
    <body>
        <div class="scroll-wrap">
            <div class="canvas">
                <svg style="position:absolute; top:0; left:0; width:565px; height:{canvas_height}px; z-index:1;" viewBox="0 0 565 {canvas_height}">
                    <defs>
                        <marker id="arrow-blue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                            <path d="M 0 1 L 10 5 L 0 9 z" fill="#1D4ED8"/>
                        </marker>
                    </defs>
                    {svg_lines}
                </svg>
                {left_content}
                <div class="gf-box">
                    <div class="match-header" style="color:#9A7400; border-bottom-color: rgba(232, 195, 58, 0.4);">{gf_title}</div>
                    <div class="team-row {w1_gf}"><span>{gf_t1}</span><span class="team-score">{gf_s1}</span></div>
                    <div style="text-align:center; font-size:11px; color:#9A7400; margin:3px 0; font-weight:800;">VS</div>
                    <div class="team-row {w2_gf}"><span>{gf_t2}</span><span class="team-score">{gf_s2}</span></div>
                    <div class="champ">👑 {champion_text}</div>
                </div>
            </div>
        </div>
    </body>
    </html>
    """
    components.html(html, height=canvas_height + 16, scrolling=False)

# ==============================================================================
# 6. TAMPILAN UTAMA APLIKASI
# ==============================================================================
st.markdown("""
<div class="nibc-hero">
    <h1 class="nibc-title">🏀 NIBC 2026</h1>
    <div class="nibc-bar"></div>
    <p class="nibc-sub">Nusantara Internal Basketball Championship · UNP Kediri · Jadwal & Klasemen Resmi</p>
</div>
""", unsafe_allow_html=True)

# Banner Pengumuman Lapangan
if STATUS_LAPANGAN.upper() != "NORMAL":
    st.error(PESAN_DELAY)
else:
    st.info("✅ Kondisi lapangan kondusif. Pertandingan berjalan sesuai jadwal.")

tab_jadwal, tab_klasemen = st.tabs(["📅 Jadwal Pertandingan", "🏆 Klasemen & Babak Final"])

# ------------------------------------------------------------------------------
# TAB 1: JADWAL PERTANDINGAN
# ------------------------------------------------------------------------------
with tab_jadwal:
    st.subheader("📅 Jadwal Pertandingan")
    days_dict, err_msg = load_jadwal_pertandingan(GSHEET_CSV_URL)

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
        st.warning("⚠️ Jadwal pertandingan belum terbaca. Pastikan akses Share pada Spreadsheet sudah diatur ke 'Anyone with the link can view'.")
        if err_msg:
            st.caption(f"Detail teknis: {err_msg}")

# ------------------------------------------------------------------------------
# TAB 2: KLASEMEN & BABAK FINAL
# ------------------------------------------------------------------------------
with tab_klasemen:
    sub_pi, sub_pa = st.tabs(["👩 Kategori Putri", "👨 Kategori Putra"])

    # KATEGORI PUTRI
    with sub_pi:
        pi_teams = [DATA_PI["TIM_1"], DATA_PI["TIM_2"], DATA_PI["TIM_3"]]
        pi_matches = [
            (DATA_PI["TIM_1"], DATA_PI["G1"][0], DATA_PI["TIM_2"], DATA_PI["G1"][1]),
            (DATA_PI["TIM_2"], DATA_PI["G2"][0], DATA_PI["TIM_3"], DATA_PI["G2"][1]),
            (DATA_PI["TIM_1"], DATA_PI["G3"][0], DATA_PI["TIM_3"], DATA_PI["G3"][1]),
        ]
        df_pi, pi_done = hitung_klasemen_3_tim(pi_teams, pi_matches)

        col_k, col_h = st.columns([1.4, 1])
        with col_k:
            st.markdown("#### 📊 Klasemen Penyisihan Putri")
            st.dataframe(style_klasemen_table(df_pi, mode="putri"), use_container_width=True, hide_index=True)
            st.caption("🟡 **Kuning:** Langsung Final · 🔵 **Biru:** Semifinal · Poin FIBA: Menang 2, Kalah 1.")
            st.download_button(
                label="📸 Unduh Gambar Klasemen Putri (PNG)",
                data=buat_gambar_klasemen(df_pi, "Klasemen Kategori Putri", mode="putri"),
                file_name="NIBC2026_Klasemen_Putri.png",
                mime="image/png",
                key="dl_klasemen_pi"
            )

        with col_h:
            st.markdown("#### 📋 Hasil Penyisihan (Game 1–3)")
            st.markdown(
                match_card_html("GAME 1 (PI) • DAY 1", DATA_PI["TIM_1"], DATA_PI["G1"][0], DATA_PI["TIM_2"], DATA_PI["G1"][1], is_putri=True) + "<br>" +
                match_card_html("GAME 2 (PI) • DAY 2", DATA_PI["TIM_2"], DATA_PI["G2"][0], DATA_PI["TIM_3"], DATA_PI["G2"][1], is_putri=True) + "<br>" +
                match_card_html("GAME 3 (PI) • DAY 2", DATA_PI["TIM_1"], DATA_PI["G3"][0], DATA_PI["TIM_3"], DATA_PI["G3"][1], is_putri=True),
                unsafe_allow_html=True
            )

        st.divider()
        st.markdown("#### 🏆 Babak Playoff Putri (Semifinal & Final)")

        r1_pi = df_pi.loc[0, "Tim"] if pi_done else "Juara Grup Putri"
        r2_pi = df_pi.loc[1, "Tim"] if pi_done else "Peringkat 2"
        r3_pi = df_pi.loc[2, "Tim"] if pi_done else "Peringkat 3"

        sf_s1, sf_s2 = DATA_PI["SF"]
        if sf_s1 > sf_s2:
            win_sf_pi = r2_pi
        elif sf_s2 > sf_s1:
            win_sf_pi = r3_pi
        else:
            win_sf_pi = "Pemenang SF"

        gf_s1, gf_s2 = DATA_PI["FINAL"]
        if gf_s1 > gf_s2:
            champ_pi = r1_pi
        elif gf_s2 > gf_s1:
            champ_pi = win_sf_pi
        else:
            champ_pi = "Menunggu Final"

        card_g4 = match_card_html("SEMIFINAL PI • DAY 2", r2_pi, sf_s1, r3_pi, sf_s2, is_putri=True)
        render_knockout_html(
            cards_col1=[card_g4],
            gf_title="🏆 FINAL PI • DAY 3",
            gf_t1=r1_pi, gf_s1=gf_s1,
            gf_t2=win_sf_pi, gf_s2=gf_s2,
            champion_text=champ_pi,
            is_single_sf=True
        )

    # KATEGORI PUTRA
    with sub_pa:
        ga_teams = [DATA_PA["A1"], DATA_PA["A2"], DATA_PA["A3"]]
        ga_matches = [
            (DATA_PA["A1"], DATA_PA["GA1"][0], DATA_PA["A2"], DATA_PA["GA1"][1]),
            (DATA_PA["A3"], DATA_PA["GA2"][0], DATA_PA["A1"], DATA_PA["GA2"][1]),
            (DATA_PA["A3"], DATA_PA["GA3"][0], DATA_PA["A2"], DATA_PA["GA3"][1]),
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
            st.dataframe(style_klasemen_table(df_ga, mode="putra"), use_container_width=True, hide_index=True)
            st.download_button(
                label="📸 Unduh Gambar Grup A (PNG)",
                data=buat_gambar_klasemen(df_ga, "Klasemen Grup A · Putra", mode="putra"),
                file_name="NIBC2026_Klasemen_Grup_A.png",
                mime="image/png",
                key="dl_klasemen_ga"
            )
            with st.expander("Lihat Skor Pertandingan Grup A", expanded=True):
                st.markdown(
                    match_card_html("GAME 1 (A | PA)", DATA_PA["A1"], DATA_PA["GA1"][0], DATA_PA["A2"], DATA_PA["GA1"][1]) + "<br>" +
                    match_card_html("GAME 2 (A | PA)", DATA_PA["A3"], DATA_PA["GA2"][0], DATA_PA["A1"], DATA_PA["GA2"][1]) + "<br>" +
                    match_card_html("GAME 3 (A | PA)", DATA_PA["A3"], DATA_PA["GA3"][0], DATA_PA["A2"], DATA_PA["GA3"][1]),
                    unsafe_allow_html=True
                )

        with col_gb:
            st.markdown("#### 📊 Klasemen Grup B")
            st.dataframe(style_klasemen_table(df_gb, mode="putra"), use_container_width=True, hide_index=True)
            st.download_button(
                label="📸 Unduh Gambar Grup B (PNG)",
                data=buat_gambar_klasemen(df_gb, "Klasemen Grup B · Putra", mode="putra"),
                file_name="NIBC2026_Klasemen_Grup_B.png",
                mime="image/png",
                key="dl_klasemen_gb"
            )
            with st.expander("Lihat Skor Pertandingan Grup B", expanded=True):
                st.markdown(
                    match_card_html("GAME 1 (B | PA)", DATA_PA["B1"], DATA_PA["GB1"][0], DATA_PA["B2"], DATA_PA["GB1"][1]) + "<br>" +
                    match_card_html("GAME 2 (B | PA)", DATA_PA["B1"], DATA_PA["GB2"][0], DATA_PA["B3"], DATA_PA["GB2"][1]) + "<br>" +
                    match_card_html("GAME 3 (B | PA)", DATA_PA["B2"], DATA_PA["GB3"][0], DATA_PA["B3"], DATA_PA["GB3"][1]),
                    unsafe_allow_html=True
                )

        st.caption("🟡 **Kuning:** Lolos Semifinal · Poin FIBA: Menang 2, Kalah 1, WO 0.")
        st.divider()
        st.markdown("#### 🏆 Babak Semifinal & Final Putra")

        juara_a = df_ga.loc[0, "Tim"] if ga_done else "Juara Grup A"
        runner_a = df_ga.loc[1, "Tim"] if ga_done else "Runner-up Grup A"
        juara_b = df_gb.loc[0, "Tim"] if gb_done else "Juara Grup B"
        runner_b = df_gb.loc[1, "Tim"] if gb_done else "Runner-up Grup B"

        sf1_s1, sf1_s2 = DATA_PA["SF1"]
        if sf1_s1 > sf1_s2:
            win_sf1 = juara_a
        elif sf1_s2 > sf1_s1:
            win_sf1 = runner_b
        else:
            win_sf1 = "Pemenang SF1"

        sf2_s1, sf2_s2 = DATA_PA["SF2"]
        if sf2_s1 > sf2_s2:
            win_sf2 = juara_b
        elif sf2_s2 > sf2_s1:
            win_sf2 = runner_a
        else:
            win_sf2 = "Pemenang SF2"

        gfa_s1, gfa_s2 = DATA_PA["FINAL"]
        if gfa_s1 > gfa_s2:
            champ_pa = win_sf1
        elif gfa_s2 > gfa_s1:
            champ_pa = win_sf2
        else:
            champ_pa = "Menunggu Final"

        card_sf1 = match_card_html("SEMIFINAL 1 (1A VS 2B) • DAY 2", juara_a, sf1_s1, runner_b, sf1_s2)
        card_sf2 = match_card_html("SEMIFINAL 2 (1B VS 2A) • DAY 2", juara_b, sf2_s1, runner_a, sf2_s2)

        render_knockout_html(
            cards_col1=[card_sf1, card_sf2],
            gf_title="🏆 FINAL PA • DAY 3",
            gf_t1=win_sf1, gf_s1=gfa_s1,
            gf_t2=win_sf2, gf_s2=gfa_s2,
            champion_text=champ_pa,
            is_single_sf=False
        )
