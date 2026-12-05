"""Visual themes for the BOJ simulator.

Set THEME below to switch the whole look:
  "classic": the original navy / blue dashboard (current default)
  "purple":  the Western Purple + White brand palette (kept on the side for later)

The CSS, the Plotly charts and the hover boxes in app.py all read from here.
`.streamlit/config.toml` styles Streamlit's own widgets and holds the classic
values; for the purple theme copy `.streamlit/config_purple.toml` over it.

Purple palette notes

Usage rules from the brand guide
- Primary: Western Purple + White, used liberally (backgrounds, headlines,
  text containers, illustrative elements).
- Secondary: Orchid and Deep Focus add depth next to Western Purple, but are not
  the only purples on a page. Grey for backgrounds (lighter via transparency).
  Black is for copy only, never a background.
- Accents (Sky, Spring, Vivid, Tiger): small, purposeful details only
  (underlines, markers); never large areas, never the dominant colour.
"""
from string import Template

THEME = "classic"   # "classic" or "purple"

# ---- Primary
WESTERN = "#4F2683"   # Western Purple, PMS 268 C
WHITE = "#FFFFFF"
# ---- Secondary
ORCHID = "#8F55E0"    # PMS 265 C (brand sheet lists web hex #8F55E0 but RGB 154,100,246 = #9A64F6)
DEEP = "#201436"      # Deep Focus, PMS 275 C
GREY = "#818284"      # Cool Gray 6C
BLACK = "#000000"     # copy only
# ---- Accents (sparingly)
SKY = "#7DEAFB"
SPRING = "#B9F876"
VIVID = "#FCF05E"
TIGER = "#F0A757"


def mix(color, pct, base="#FFFFFF"):
    """Colour at pct% opacity over base: how 'a transparency' of a brand colour looks."""
    c=[int(color[i:i+2],16) for i in (1,3,5)]; b=[int(base[i:i+2],16) for i in (1,3,5)]
    return "#%02X%02X%02X" % tuple(round(b[k]+(c[k]-b[k])*pct/100) for k in range(3))


# Tints used for backgrounds, borders and containers
TINT = mix(WESTERN, 6)        # sidebar, soft containers
TINT2 = mix(WESTERN, 12)      # selected items, pills
LINE = mix(WESTERN, 20)       # borders and dividers
GREY_BG = mix(GREY, 14)       # light grey background
GREY_LINE = mix(GREY, 35)     # chart gridlines / axis
COPY_SOFT = "rgba(0,0,0,.66)" # secondary copy: black with transparency

# ---- Chart colours
PURPLE_CHART = dict(
    is_curve=WESTERN, lm_curve=ORCHID, pc_curve=DEEP,
    marker_base=DEEP, marker_scenario=TIGER,   # Tiger accent: one small marker
    irf_line=WESTERN, irf_band="rgba(79,38,131,.15)",
    no_policy=GREY, with_policy=WESTERN,
    grid=mix(GREY, 22), axis=GREY_LINE, text="rgba(0,0,0,.78)",
    hover_bg=WHITE, hover_border=WESTERN, hover_text=DEEP,
    tick=GREY_LINE, irf_zero=GREY_LINE, policy_zero=GREY_LINE, policy_text="rgba(0,0,0,.78)",
    label_text=DEEP, policy_grid=mix(GREY, 22),
)

CLASSIC_CHART = dict(
    is_curve="#2365bd", lm_curve="#1d2b3e", pc_curve="#087d71",
    marker_base="#1d2b3e", marker_scenario="#2365bd",
    irf_line="#2365bd", irf_band="rgba(35,101,189,.15)",
    no_policy="#94a3b8", with_policy="#103866",
    grid="#e8edf5", axis="#bfcada", tick="#dce5f1", text="#465773",
    irf_zero="#9aa9bc", policy_zero="#bfcbd9", policy_text="#334155",
    label_text="#435873", policy_grid="#edf2f7",
    hover_bg="#ffffff", hover_border="#103866", hover_text="#102a4c",
)

# Tokens for the shared (theme-independent) layout rules: home page, nav cards.
PURPLE_TOKENS = dict(primary=WESTERN, deep=DEEP, accent=ORCHID, tint=TINT, tint2=TINT2,
                     line=LINE, soft=COPY_SOFT, white=WHITE, ink=BLACK)
CLASSIC_TOKENS = dict(primary="#103866", deep="#13263d", accent="#2365bd", tint="#f5f8fd",
                      tint2="#e6f0fc", line="#dfe7f1", soft="#65748a", white="#ffffff", ink="#1d2b3e")

CHART = PURPLE_CHART if THEME == "purple" else CLASSIC_CHART
TOKENS = PURPLE_TOKENS if THEME == "purple" else CLASSIC_TOKENS

_PURPLE_CSS = Template("""
:root{--western:$western;--orchid:$orchid;--deep:$deep;--tint:$tint;--line:$line}
html,body,[class*="css"],.stApp{font-family:'Segoe UI',Inter,Arial,sans-serif;color:$black}
.stApp,[data-testid="stAppViewContainer"]{background:$white!important;color:$black}
header[data-testid="stHeader"],[data-testid="stHeader"]{background:rgba(255,255,255,.96)!important;border-bottom:1px solid $line!important}
#MainMenu,footer{visibility:hidden}
.block-container{max-width:1650px;padding:4rem 2.2rem 3.2rem}

/* Sidebar */
[data-testid="stSidebar"]{background:$tint!important;border-right:1px solid $line!important}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{padding:1.1rem .9rem 1.5rem}
[data-testid="stSidebar"] label{font-size:.82rem}
[data-testid="stSidebar"] *{accent-color:$western}
[data-testid="stSidebar"] [data-testid="stSlider"]{margin-bottom:.25rem}
[data-testid="stSidebar"] [data-testid="stSlider"] [data-testid="stWidgetLabel"] p{font-size:.82rem;font-weight:600;color:$deep}
[data-testid="stSidebar"] [data-testid="stSlider"] div[data-baseweb="slider"]{padding-top:0.45rem}
[data-testid="stSidebar"] [data-testid="stSlider"] [data-testid="stTickBar"]{font-size:.68rem}
[data-testid="stSlider"] [role="slider"]{background-color:$western!important;border-color:$western!important;box-shadow:0 0 0 1px $western!important}
[data-testid="stSlider"] [data-baseweb="slider"] div[style*="rgb(255, 75, 75)"],
[data-testid="stSlider"] [data-baseweb="slider"] div[style*="rgb(255,75,75)"]{background:$western!important}
[data-testid="stSlider"] [data-testid="stThumbValue"]{color:$western!important;font-weight:700}
[data-testid="stSlider"] [data-testid="stTickBar"]{color:$grey!important}
[data-testid="stSidebar"] div[data-testid="stRadio"] label{border-radius:9px;padding:.30rem .45rem;margin:.12rem 0}
[data-testid="stSidebar"] div[data-testid="stRadio"] label:has(input:checked),
[data-testid="stRadio"] label:has(input:checked){background:$tint2!important}
[data-testid="stSidebar"] div[data-testid="stRadio"] label p{font-size:.91rem;font-weight:560}
[data-testid="stSidebar"] div[data-testid="stRadio"] label:has(input:checked) p{color:$western;font-weight:750}
[data-testid="stSidebar"] div[data-testid="stRadio"] [data-testid="stMarkdownContainer"] p{line-height:1.38}
[data-testid="stRadio"] input{accent-color:$western!important}
[data-testid="stSidebar"] [data-testid="stExpander"]{border:1px solid $line;border-radius:9px;background:$white}

/* Buttons */
.stButton button,[data-testid="stSidebar"] button[kind="secondary"],[data-testid="stSidebar"] button[kind="primary"]{border-radius:9px;font-weight:650}
button[kind="primary"],button[data-testid="baseButton-primary"],[data-testid="stButton"] button[kind="primary"]{background:$western!important;color:$white!important;border:1px solid $western!important}
button[kind="primary"]:hover,button[data-testid="baseButton-primary"]:hover{background:$deep!important;border-color:$deep!important}
button[kind="secondary"],button[data-testid="baseButton-secondary"]{color:$western!important;background:$white!important;border:1px solid $line!important}
button[kind="secondary"]:hover,button[data-testid="baseButton-secondary"]:hover{border-color:$orchid!important;color:$orchid!important}

/* Masthead: Deep Focus to Western Purple, white text, small Sky accent rule */
.boj-header{display:flex;align-items:center;justify-content:center;gap:20px;padding:20px 26px 21px!important;margin:0 0 20px!important;
  background:linear-gradient(120deg,$deep 0%,$western 100%)!important;border-radius:14px;border-bottom:4px solid $sky;position:relative;z-index:1}
.boj-brand-mark{font-size:40px;line-height:1}
.boj-brand-text{border-left:2px solid rgba(255,255,255,.45);padding-left:19px}
.boj-brand-title{font-family:Georgia,'Times New Roman',serif;font-size:29px;line-height:1.13;letter-spacing:-.6px;color:$white!important;font-weight:700}
.boj-brand-sub{font-size:13px;color:rgba(255,255,255,.85)!important;margin-top:4px;letter-spacing:.3px}

/* Headlines and containers */
.boj-page-title{font-family:Georgia,'Times New Roman',serif;font-size:29px;font-weight:750;line-height:1.18;color:$western!important;margin:5px 0 5px;display:inline-block;border-bottom:3px solid $sky;padding-bottom:3px}
.boj-page-sub{color:$copysoft;font-size:13px;margin:6px 0 18px}
.boj-section{font-size:15px;font-weight:750;color:$western;margin:16px 0 9px;border-left:4px solid $orchid;padding-left:10px}
.boj-side-title{font-size:14px;font-weight:800;color:$deep;margin:6px 0 9px}
.boj-hairline{border-top:1px solid $line;margin:15px 0 17px}
.boj-pill{display:inline-block;background:$western;color:$white;padding:6px 11px;border-radius:6px;font-size:12px;font-weight:700;white-space:nowrap}
.boj-soft-pill{display:inline-block;background:$tint2;color:$western;padding:5px 10px;border-radius:7px;font-size:11px;font-weight:700}
.boj-card{border:1px solid $line;border-radius:13px;background:$white;padding:16px 18px;box-shadow:0 2px 8px rgba(79,38,131,.08);margin-bottom:14px}
.boj-card-heading{font-size:17px;font-weight:760;color:$deep}
.boj-card-desc{font-size:12px;color:$copysoft;margin:3px 0 6px}
.boj-kpi{min-height:116px;border:1px solid $line;border-left:5px solid $western;border-radius:12px;background:linear-gradient(130deg,$white,$tint2)!important;padding:15px 17px;margin-bottom:12px}
.boj-kpi-label{font-size:12px;color:$western;font-weight:700}
.boj-kpi-value{font-size:29px;font-weight:750;letter-spacing:-1px;color:$deep;margin-top:8px;line-height:1.12}
.boj-kpi-foot{font-size:11px;color:$copysoft;margin-top:9px}
.boj-tiny{font-size:11px;color:$copysoft}
.boj-note{font-size:11px;color:$copysoft;margin-top:5px}
.boj-placeholder{background:$tint;border:1px dashed $orchid;border-radius:10px;padding:20px 18px;color:$deep;font-size:13px;line-height:1.6}
.boj-feature-list{background:$tint;border-radius:8px;padding:10px 13px;margin:7px 0;color:$deep;font-size:12px;line-height:1.8}
.boj-summary-line{background:$tint;border-left:3px solid $orchid;border-radius:8px;padding:11px 14px;margin:5px 0;font-size:13px;color:$deep}
.boj-card-tab{display:flex;align-items:center;gap:10px;border-bottom:1px solid $line;padding-bottom:11px;margin-bottom:10px}
.boj-table{border-collapse:collapse;width:100%;font-size:12px}
.boj-table td{border-bottom:1px solid $greyline;padding:8px 7px}
.boj-table td:first-child{color:$copysoft}
.boj-table td:last-child{font-weight:600;color:$deep;text-align:right}
div[data-testid="stPlotlyChart"],[data-testid="stPlotlyChart"]{border-radius:8px;overflow:hidden;background:$white}
[data-testid="stVerticalBlockBorderWrapper"]>div,[data-testid="stContainer"]{border-color:$line}

/* Tabs */
[data-testid="stTabs"] [data-baseweb="tab-list"]{gap:10px;border-bottom:1px solid $line}
[data-testid="stTabs"] button{font-weight:600;color:$copysoft;border-radius:8px 8px 0 0;padding:8px 13px}
[data-testid="stTabs"] button[aria-selected="true"]{background:$tint2!important;color:$western!important;border-bottom:2px solid $western!important}
[data-testid="stTabs"] [data-baseweb="tab-highlight"]{background:$western!important}
[data-testid="stTabs"] button:hover{color:$western!important}

@media (max-width:1000px){.block-container{padding:.6rem 1rem 2rem}.boj-brand-title{font-size:22px}.boj-page-title{font-size:23px}}
""")


_CLASSIC_CSS = r"""
:root{--boj:#103866;--bojblue:#2365bd;--bojed:#dfe8f4;--ink:#1d2b3e;--muted:#64748b}
html,body,[class*="css"],.stApp{font-family:'Segoe UI',Inter,Arial,sans-serif;color:var(--ink)}
.stApp{background:#fff}
header[data-testid="stHeader"]{background:rgba(255,255,255,.94);border-bottom:1px solid #e5ebf4}
#MainMenu,footer{visibility:hidden}
.block-container{max-width:1650px;padding:4rem 2.2rem 3.2rem}
[data-testid="stSidebar"]{background:linear-gradient(155deg,#f8fafe 0%,#f2f6fc 100%);border-right:1px solid #e1e8f2}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{padding:1.1rem .9rem 1.5rem}
[data-testid="stSidebar"] label{font-size:.82rem}
[data-testid="stSidebar"] [data-testid="stSlider"]{margin-bottom:.25rem}
[data-testid="stSidebar"] [data-testid="stSlider"] [data-testid="stWidgetLabel"] p{font-size:.82rem;font-weight:600;color:#24364f}
[data-testid="stSidebar"] [data-testid="stSlider"] div[data-baseweb="slider"]{padding-top:0.45rem}
[data-testid="stSidebar"] [data-testid="stSlider"] [role="slider"]{background:#2b72c8!important}
[data-testid="stSidebar"] [data-testid="stSlider"] [data-testid="stTickBar"]{font-size:.68rem}
[data-testid="stSidebar"] div[data-testid="stRadio"] label{border-radius:9px;padding:.30rem .45rem;margin:.12rem 0}
[data-testid="stSidebar"] div[data-testid="stRadio"] label:has(input:checked){background:#dceafc}
[data-testid="stSidebar"] div[data-testid="stRadio"] label p{font-size:.91rem;font-weight:560}
[data-testid="stSidebar"] div[data-testid="stRadio"] label:has(input:checked) p{color:#103866;font-weight:750}
[data-testid="stSidebar"] div[data-testid="stRadio"] [data-testid="stMarkdownContainer"] p{line-height:1.38}
[data-testid="stSidebar"] div[data-testid="stRadio"] input{accent-color:#2469bb}
[data-testid="stSidebar"] button[kind="secondary"], [data-testid="stSidebar"] button[kind="primary"]{border-radius:8px;font-weight:650}
[data-testid="stSidebar"] button[kind="primary"]{background:var(--boj);border:1px solid var(--boj)}
[data-testid="stSidebar"] [data-testid="stExpander"]{border:1px solid #dce4ed;border-radius:9px;background:#fff}
.stButton button{border-radius:9px;font-weight:650}
.boj-header{display:flex;align-items:center;justify-content:center;gap:20px;padding:10px 0 16px;margin-bottom:16px;border-bottom:1px solid #d8e2ef}
.boj-brand-mark{font-size:40px;line-height:1;filter:grayscale(1);opacity:.75}
.boj-brand-text{border-left:2px solid #c2cfe2;padding-left:19px}
.boj-brand-title{font-family:Georgia,'Times New Roman',serif;font-size:29px;line-height:1.13;letter-spacing:-.6px;color:#101926;font-weight:700}
.boj-brand-sub{font-size:13px;color:#59687b;margin-top:4px;letter-spacing:.3px}
.boj-page-title{font-family:Georgia,'Times New Roman',serif;font-size:29px;font-weight:750;line-height:1.18;color:#0e1c2e;margin:5px 0 5px}
.boj-page-sub{color:#65748a;font-size:13px;margin-bottom:18px}
.boj-section{font-size:15px;font-weight:750;color:#18283e;margin:14px 0 8px}
.boj-side-title{font-size:14px;font-weight:800;color:#172b44;margin:6px 0 9px}
.boj-hairline{border-top:1px solid #dce5f1;margin:15px 0 17px}
.boj-pill{display:inline-block;background:#103866;color:#fff;padding:6px 11px;border-radius:6px;font-size:12px;font-weight:700;white-space:nowrap}
.boj-soft-pill{display:inline-block;background:#e6f0fc;color:#154a84;padding:5px 10px;border-radius:7px;font-size:11px;font-weight:700}
.boj-card{border:1px solid #dfe7f1;border-radius:13px;background:#fff;padding:16px 18px;box-shadow:0 2px 6px rgba(26,48,79,.055);margin-bottom:14px}
.boj-card-heading{font-size:17px;font-weight:760;color:#13263d}
.boj-card-desc{font-size:12px;color:#6a788b;margin:3px 0 6px}
.boj-kpi{min-height:116px;border:1px solid #dbe7f5;border-radius:12px;background:linear-gradient(130deg,#f8fbff,#e9f2fd);padding:15px 17px;margin-bottom:12px}
.boj-kpi-label{font-size:12px;color:#33465e;font-weight:650}
.boj-kpi-value{font-size:29px;font-weight:750;letter-spacing:-1px;color:#122339;margin-top:8px;line-height:1.12}
.boj-kpi-foot{font-size:11px;color:#68788d;margin-top:9px}
.boj-tiny{font-size:11px;color:#7a8799}
.boj-note{font-size:11px;color:#6d7e92;margin-top:5px}
.boj-placeholder{background:#f5f8fd;border:1px dashed #bfd0e6;border-radius:10px;padding:20px 18px;color:#556780;font-size:13px;line-height:1.6}
.boj-feature-list{background:#f2f7fd;border-radius:8px;padding:10px 13px;margin:7px 0;color:#234365;font-size:12px;line-height:1.8}
.boj-summary-line{background:#f5f8fd;border-radius:8px;padding:11px 14px;margin:5px 0;font-size:13px;color:#1b3451}
.boj-card-tab{display:flex;align-items:center;gap:10px;border-bottom:1px solid #e5edf6;padding-bottom:11px;margin-bottom:10px}
.boj-table{border-collapse:collapse;width:100%;font-size:12px}
.boj-table td{border-bottom:1px solid #e5ebf3;padding:8px 7px}
.boj-table td:first-child{color:#6c7b8e}
.boj-table td:last-child{font-weight:600;color:#253e5c;text-align:right}
div[data-testid="stPlotlyChart"]{border-radius:8px;overflow:hidden}
[data-testid="stTabs"] [data-baseweb="tab-list"]{gap:10px;border-bottom:1px solid #dfe8f3}
[data-testid="stTabs"] button{font-weight:600;color:#42556e;border-radius:8px 8px 0 0;padding:8px 13px}
[data-testid="stTabs"] button[aria-selected="true"]{background:#e6f0fc;color:#103866}
@media (max-width:1000px){.block-container{padding:.6rem 1rem 2rem}.boj-brand-title{font-size:22px}.boj-page-title{font-size:23px}}


/* V7.1: fallback visual styling when Streamlit Cloud has not received
   .streamlit/config.toml.  Native widgets should NOT default to red. */
[data-testid="stAppViewContainer"], .stApp {background:#ffffff!important;color:#1d2b3e!important}
[data-testid="stHeader"] {background-color:#ffffff!important;border-bottom:1px solid #dee6f2!important}
[data-testid="stSidebar"] {background:#f5f8fd!important;border-right:1px solid #dde6f2!important}
[data-testid="stSidebar"] * {accent-color:#2365bd}
[data-testid="stSlider"] [role="slider"] {background-color:#2365bd!important;border-color:#2365bd!important;box-shadow:0 0 0 1px #2365bd!important}
[data-testid="stSlider"] [data-baseweb="slider"] [style*="background"] {accent-color:#2365bd!important}
[data-testid="stSlider"] [data-baseweb="slider"] div[style*="rgb(255, 75, 75)"],
[data-testid="stSlider"] [data-baseweb="slider"] div[style*="rgb(255,75,75)"] {background:#2365bd!important}
[data-testid="stSlider"] [data-testid="stThumbValue"] {color:#103866!important}
[data-testid="stSlider"] [data-testid="stTickBar"] {color:#66778e!important}
button[kind="primary"],button[data-testid="baseButton-primary"],
[data-testid="stButton"] button[kind="primary"] {background:#103866!important;color:#ffffff!important;border:1px solid #103866!important}
button[kind="primary"]:hover,button[data-testid="baseButton-primary"]:hover {background:#185394!important;border-color:#185394!important}
button[kind="secondary"],button[data-testid="baseButton-secondary"] {color:#103866!important;background:#ffffff!important;border:1px solid #c8d6e8!important}
button[kind="secondary"]:hover,button[data-testid="baseButton-secondary"]:hover {border-color:#2365bd!important;color:#2365bd!important}
[data-testid="stTabs"] button[aria-selected="true"] {background:#e5f0ff!important;color:#103866!important;border-bottom:2px solid #2365bd!important}
[data-testid="stTabs"] [data-baseweb="tab-highlight"] {background:#2365bd!important}
[data-testid="stTabs"] button:hover {color:#103866!important}
[data-testid="stRadio"] label:has(input:checked) {background:#dceafc!important}
[data-testid="stRadio"] input {accent-color:#2365bd!important}
.boj-header {position:relative;z-index:1;padding:16px 0 22px!important;margin-top:0!important;margin-bottom:18px!important;background:#ffffff!important}
.boj-brand-title{color:#101926!important}
.boj-brand-sub{color:#59687b!important}
.boj-page-title{color:#0e1c2e!important}
.boj-kpi{background:linear-gradient(130deg,#f8fbff,#eaf2fc)!important;border:1px solid #dce7f5!important}
[data-testid="stVerticalBlockBorderWrapper"] > div,
[data-testid="stContainer"] {border-color:#dfe7f1}
[data-testid="stPlotlyChart"] {background:#fff}

"""

# Layout rules shared by both themes (home page hero, navigation cards, steps).
_SHARED_CSS = Template("""
.boj-hero{background:$tint;border:1px solid $line;border-left:6px solid $primary;border-radius:14px;padding:24px 28px;margin:4px 0 22px}
.boj-eyebrow{font-size:11px;font-weight:800;letter-spacing:1.6px;color:$accent;text-transform:uppercase;margin-bottom:8px}
.boj-hero-title{font-family:Georgia,'Times New Roman',serif;font-size:28px;line-height:1.2;font-weight:750;color:$primary;margin-bottom:10px}
.boj-hero-text{font-size:14.5px;line-height:1.65;color:$ink;max-width:980px}
.boj-nav-title{font-family:Georgia,'Times New Roman',serif;font-size:21px;font-weight:750;color:$deep;margin:12px 0 4px}
.boj-nav-tag{font-size:13.5px;color:$soft;margin-bottom:12px}
.boj-nav-list{margin:0 0 14px;padding-left:19px;min-height:6.3em;font-size:13px;line-height:1.75;color:$ink}
.boj-step{background:$white;border:1px solid $line;border-radius:12px;padding:14px 16px;height:100%}
.boj-step-num{display:inline-block;width:26px;height:26px;line-height:26px;text-align:center;border-radius:50%;background:$primary;color:$white;font-weight:800;font-size:13px;margin-bottom:8px}
.boj-step-title{font-size:14px;font-weight:750;color:$deep;margin-bottom:4px}
.boj-step-text{font-size:12.5px;line-height:1.55;color:$soft}
""")


def css():
    """The full stylesheet for the active theme."""
    shared = _SHARED_CSS.substitute(TOKENS)
    if THEME != "purple":
        return _CLASSIC_CSS + shared
    return shared + _purple_css()


def _purple_css():
    return _PURPLE_CSS.substitute(
        western=WESTERN, orchid=ORCHID, deep=DEEP, grey=GREY, black=BLACK, white=WHITE,
        sky=SKY, tint=TINT, tint2=TINT2, line=LINE, greyline=GREY_LINE, copysoft=COPY_SOFT)
