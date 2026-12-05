"""BOJ Macroeconomic Policy Simulator — V7 visual redesign.

Layout: Home / Structural IS-LM / Empirical VAR, inspired by the team's
approved mockups. Economics, baseline configuration and IRF loading are kept
in separate modules so data calibration requires no interface rewrite.
"""
from dataclasses import asdict
from pathlib import Path
import html

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from config import get_baseline, BASELINE_LABEL, BASELINE_PERIOD
from model import (
    apply_shocks, solve, is_interest, lm_interest, price_level,
    baseline_checks,
)
from var_io import load_irf
from policy_simulation import simulate, VARIABLES, LABELS, UNITS
from fitted_var import FittedVAR

st.set_page_config(
    page_title="BOJ | Macroeconomic Policy Simulator",
    page_icon="🏛️", layout="wide", initial_sidebar_state="expanded",
)

@st.cache_resource(show_spinner="Estimating quarterly Japanese VAR…")
def fit_four_var(master_path, esri_path):
    return FittedVAR.fit(master_path, esri_path)

NAVY = "#103866"
BLUE = "#2365bd"
INK = "#1d2b3e"
MUTED = "#64748b"
GRID = "#e8edf5"
BASE = "#64748b"
GREEN = "#087d71"

st.markdown("""
<style>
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

</style>
""", unsafe_allow_html=True)


def header():
    st.markdown('''<div class="boj-header"><div class="boj-brand-mark">🏛️</div>
    <div class="boj-brand-text"><div class="boj-brand-title">BOJ Macroeconomic Policy Simulator</div>
    <div class="boj-brand-sub">Bank of Japan &nbsp;|&nbsp; Macroeconomic Policy Project</div></div></div>''', unsafe_allow_html=True)


def page_title(title, subtitle, icon="▥"):
    st.markdown(f'<div class="boj-page-title">{icon}&nbsp; {html.escape(title)}</div><div class="boj-page-sub">{html.escape(subtitle)}</div>',unsafe_allow_html=True)


def card_heading(label, description="", pill=None):
    badge=f'<span class="boj-pill">{html.escape(pill)}</span>' if pill else ''
    st.markdown(f'<div class="boj-card-tab">{badge}<div><div class="boj-card-heading">{html.escape(label)}</div><div class="boj-card-desc">{html.escape(description)}</div></div></div>',unsafe_allow_html=True)


def kpi(label, value, sub="", icon="▥"):
    st.markdown(f'''<div class="boj-kpi"><div class="boj-kpi-label">{icon} &nbsp;{html.escape(label)}</div>
        <div class="boj-kpi-value">{html.escape(str(value))}</div><div class="boj-kpi-foot">{html.escape(sub)}</div></div>''', unsafe_allow_html=True)


def fig_style(fig, height=340, mini=False):
    fig.update_layout(
        height=height, template="plotly_white", paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
        margin=dict(l=48 if not mini else 27,r=14,t=28 if not mini else 15,b=46 if not mini else 24),
        font=dict(family="Segoe UI, Arial",size=11 if not mini else 9,color="#465773"),
        showlegend=not mini, legend=dict(orientation="h",x=0.0,y=-.27,font=dict(size=10)),
        hovermode="x unified",
    )
    fig.update_xaxes(showline=True,linecolor="#bfcada",gridcolor=GRID,zeroline=False,ticks="outside",tickcolor="#dce5f1")
    fig.update_yaxes(showline=True,linecolor="#bfcada",gridcolor=GRID,zeroline=False,ticks="outside",tickcolor="#dce5f1")
    return fig


def _domain(base, scenario, p0, p1):
    center=(base.y+scenario.y)*.5
    span=max(.15,abs(base.y-scenario.y)*3.2, center*.28)
    low=max(max(p0.g,p1.g)+.002,center-span/2)
    high=min(min(p0.a1,p1.a1)*.94,center+span/2)
    if high<low+.02:
        low=max(max(p0.g,p1.g)+.001,min(base.y,scenario.y)*.92)
        high=min(min(p0.a1,p1.a1)*.99,max(base.y,scenario.y)*1.08)
    return np.linspace(low,high,200)


def equilibrium_markers(fig, base, scen, price=False):
    same=abs(base.y-scen.y)<1e-7 and abs((base.p if price else base.i)-(scen.p if price else scen.i))<1e-7
    for eq,name,color in [(base,"E₀",INK)]+([] if same else [(scen,"E₁",BLUE)]):
        yval=(eq.p*100 if price else eq.i*100)
        fig.add_trace(go.Scatter(x=[eq.y],y=[yval],mode="markers+text",name=name,
            marker=dict(color=color,size=11,line=dict(color="white",width=1.5)),text=[name],
            textposition="top right",showlegend=False,hovertemplate=f"{name}: Y=%{{x:.4f}}, value=%{{y:.3f}}<extra></extra>"))
        fig.add_shape(type="line",x0=eq.y,x1=eq.y,y0=0 if not price else min(base.p,scen.p)*100-6,y1=yval,
            line=dict(color=color,width=1,dash="dot",))
    return fig


def draw_is_lm(base,scen,p0,p1,mini=False):
    xs=_domain(base,scen,p0,p1)
    fig=go.Figure()
    changed=any(abs(getattr(p0,k)-getattr(p1,k))>1e-10 for k in ('a1','a2','beta','money','g','pi_e','chi','lam','mu','eta'))
    variants=[(p0,base,"Baseline","dot",.65),(p1,scen,"Scenario","solid",1)] if changed else [(p0,base,"Baseline","solid",1)]
    for par,eq,label,dash,opacity in variants:
        iv=np.array([is_interest(float(x),par) for x in xs])*100
        lv=np.array([lm_interest(float(x),eq.p,par) for x in xs])*100
        fig.add_trace(go.Scatter(x=xs,y=iv,name="IS · "+label,mode="lines",line=dict(color=BLUE,width=2.8,dash=dash),opacity=opacity))
        fig.add_trace(go.Scatter(x=xs,y=lv,name="LM · "+label,mode="lines",line=dict(color=INK,width=2.8,dash=dash),opacity=opacity))
    equilibrium_markers(fig,base,scen)
    fig.update_xaxes(title=None if mini else "Current output Y (model units)")
    fig.update_yaxes(title=None if mini else "Nominal interest rate i (%)")
    # Prevent extreme curve tails from flattening the interesting range near equilibrium.
    rates=[base.i*100,scen.i*100]; pad=max(1.8,abs(rates[1]-rates[0])*2.8)
    fig.update_yaxes(range=[min(rates)-pad,max(rates)+pad])
    return fig_style(fig,220 if mini else 360,mini=mini)


def draw_pc(base,scen,p0,p1,mini=False):
    xs=_domain(base,scen,p0,p1)
    fig=go.Figure()
    changed=any(abs(getattr(p0,k)-getattr(p1,k))>1e-10 for k in ('a1','a2','beta','money','g','pi_e','chi','lam','mu','eta'))
    variants=[(p0,base,"Baseline","dot",.65),(p1,scen,"Scenario","solid",1)] if changed else [(p0,base,"Baseline","solid",1)]
    for par,eq,label,dash,opacity in variants:
        vals=[]
        for x in xs:
            try:
                val=price_level(float(x),eq.i,par)
                vals.append(val*100 if np.isfinite(val) and 0<val<4 else np.nan)
            except (ValueError,ZeroDivisionError,OverflowError):
                vals.append(np.nan)
        fig.add_trace(go.Scatter(x=xs,y=vals,name="PC · "+label,mode="lines",line=dict(color=GREEN,width=2.8,dash=dash),opacity=opacity))
    equilibrium_markers(fig,base,scen,price=True)
    levels=[base.p*100,scen.p*100];pad=max(5,abs(levels[1]-levels[0])*2.8)
    fig.update_yaxes(range=[min(levels)-pad,max(levels)+pad],title=None if mini else "Price level (baseline index = 100)")
    fig.update_xaxes(title=None if mini else "Current output Y (model units)")
    return fig_style(fig,220 if mini else 360,mini=mini)


def irf_chart(df,var,mini=False):
    df=df.sort_values("horizon")
    x=df.horizon.to_list()
    fig=go.Figure()
    fig.add_trace(go.Scatter(x=x+x[::-1],y=df.upper.to_list()+df.lower.to_list()[::-1],
        mode="lines",line=dict(color="rgba(0,0,0,0)"),fill="toself",fillcolor="rgba(35,101,189,.15)",name="Confidence band",hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=x,y=df.response,name="IRF",mode="lines",line=dict(color=BLUE,width=2.5)))
    fig.add_hline(y=0,line_width=1,line_dash="dash",line_color="#9aa9bc")
    fig.update_xaxes(title=None if mini else "Horizon (periods)")
    fig.update_yaxes(title=None if mini else var)
    return fig_style(fig,96 if mini else 192,mini=mini)


def placeholder_irf():
    st.markdown('''<div class="boj-placeholder"><b>Awaiting empirical VAR results</b><br>
        This panel is ready for Member 5’s estimated impulse responses. Once the IRF CSV is supplied, the response curves and confidence intervals will appear here. No artificial estimates are displayed.</div>''',unsafe_allow_html=True)


baseline=get_baseline()
if "shocks" not in st.session_state:
    st.session_state.shocks={"a1":0.,"a2":0.,"money":0.,"g":0.,"pi_e":0.,"beta":0.}


def reset_shocks():
    for key in st.session_state.shocks:
        st.session_state.shocks[key]=0.0
        st.session_state["shock_"+key]=0.0


def reset_var():
    for key in ["v7_selected_shock","v7_horizon"]:
        st.session_state.pop(key,None)


if "_pending_nav" in st.session_state:
    st.session_state["page_nav"]=st.session_state.pop("_pending_nav")

with st.sidebar:
    st.markdown('<div class="boj-side-title">▧ &nbsp; Navigation</div>',unsafe_allow_html=True)
    page=st.radio("Navigation",["Home (Overview)","Main Model — IS–LM","Policy Response & Dynamic Simulation"],label_visibility="collapsed",key="page_nav")
    st.markdown('<div class="boj-hairline"></div>',unsafe_allow_html=True)

with st.container():
    header()

try:
    eq0=solve(baseline)
    par1=apply_shocks(baseline,st.session_state.shocks)
    eq1=solve(par1,reference_y=eq0.y)
    scenario_error=None
except (ValueError,OverflowError,ZeroDivisionError) as exc:
    scenario_error=str(exc)
    eq0=solve(baseline)
    eq1=eq0
    par1=baseline


if page.startswith("Home"):
    page_title("Project Overview","Theoretical simulation and empirical evidence for Japan","⌂")
    t1,t2,t3=st.tabs(["Overview","Main Model — IS–LM","Policy Response & Dynamic Simulation"])
    with t1:
        left,right=st.columns(2,gap="medium")
        with left:
            with st.container(border=True):
                card_heading("Main Model — IS–LM","Structural equilibrium and macroeconomic shock simulation",pill="MAIN MODEL")
                c1,c2=st.columns(2,gap="small")
                with c1:
                    st.markdown('<div class="boj-section">IS–LM Diagram</div>',unsafe_allow_html=True)
                    st.plotly_chart(draw_is_lm(eq0,eq0,baseline,baseline,mini=True),use_container_width=True,config={"displayModeBar":False})
                with c2:
                    st.markdown('<div class="boj-section">Phillips Curve / Price Level</div>',unsafe_allow_html=True)
                    st.plotly_chart(draw_pc(eq0,eq0,baseline,baseline,mini=True),use_container_width=True,config={"displayModeBar":False})
                st.markdown('<div class="boj-feature-list">✓&nbsp; Simulate monetary, fiscal and productivity shocks<br>✓&nbsp; Visualize equilibrium and price adjustment</div>',unsafe_allow_html=True)
                if st.button("Open IS–LM Simulator  →",use_container_width=True,type="primary",key="home_model"):
                    st.session_state["_pending_nav"]="Main Model — IS–LM"
                    st.rerun()
        with right:
            with st.container(border=True):
                card_heading("Policy Response & Dynamic Simulation","Empirical dynamic responses of Japanese macroeconomic variables")
                root=Path(__file__).parent
                try:
                    _m=fit_four_var(str(root/'BOJ_Master_Dataset.csv'),
                                    str(root/'data'/'esri_investment_quarterly.csv'))
                    _rsp=_m.impulse_response(5.0,12)
                    _cumulative=np.cumsum(_rsp[:,:3],axis=0)
                    for _j,_name in [(0,'Output (Y)'),(1,'Price Level (P)'),(2,'Investment (K)'),(3,'Policy Rate (i)')]:
                        _values=_cumulative[:,_j] if _j<3 else _rsp[:,3]
                        _fig=go.Figure(go.Scatter(x=np.arange(13),y=_values,mode='lines',
                            line=dict(color='#173B68',width=2.3)))
                        _fig.update_layout(height=118,margin=dict(l=8,r=8,t=5,b=12),
                            paper_bgcolor='white',plot_bgcolor='white',showlegend=False,
                            xaxis=dict(showgrid=False,showticklabels=False),
                            yaxis=dict(gridcolor='#edf2f7',tickfont=dict(size=8)))
                        st.markdown(f'<div style="font-size:11px;font-weight:650;color:#435873">{_name}</div>',unsafe_allow_html=True)
                        st.plotly_chart(_fig,use_container_width=True,config={'displayModeBar':False},key=f'home_fourvar_{_j}')
                    st.caption('Four-variable VAR preview: identified +5bp monetary rate innovation, Cholesky ordering.')
                except (ValueError,OSError,KeyError,TypeError,np.linalg.LinAlgError) as exc:
                    st.info(f'VAR preview unavailable: {exc}')
                st.markdown('<div class="boj-feature-list">✓&nbsp; Compare monetary/fiscal scenarios<br>✓&nbsp; Inspect five dynamic economic outcomes</div>',unsafe_allow_html=True)
                if st.button("Open Policy Simulator  →",use_container_width=True,key="home_var"):
                    st.session_state["_pending_nav"]="Policy Response & Dynamic Simulation"
                    st.rerun()
        st.markdown('<div class="boj-section">▥ &nbsp; Key Variables (Baseline Summary)</div>',unsafe_allow_html=True)
        a,b,c=st.columns(3,gap="medium")
        with a:kpi("Output (Y)",f"{eq0.y:.3f}","Model units","↗")
        with b:kpi("Nominal interest (i)",f"{eq0.i*100:.2f}%","Baseline interest rate","▥")
        with c:kpi("Price level (P)",f"{eq0.p*100:.2f}","Normalized price index","◇")
        st.markdown(f'<div class="boj-note">{html.escape(BASELINE_LABEL)} · {html.escape(BASELINE_PERIOD)}</div>',unsafe_allow_html=True)
    with t2:
        st.markdown('<div class="boj-summary-line">The structural IS–LM simulator is available through the left navigation menu.</div>',unsafe_allow_html=True)
        if st.button("Go to IS–LM Simulator",key="tab_model"):
            st.session_state["_pending_nav"]="Main Model — IS–LM";st.rerun()
    with t3:
        st.markdown('<div class="boj-summary-line">Compare dynamic shock responses with and without monetary or fiscal intervention.</div>',unsafe_allow_html=True)
        if st.button("Go to Policy Simulator",key="tab_var"):
            st.session_state["_pending_nav"]="Policy Response & Dynamic Simulation";st.rerun()

elif page.startswith("Main"):
    with st.sidebar:
        st.markdown('<div class="boj-side-title">☷ &nbsp; Economic Shock Controls</div>',unsafe_allow_html=True)
        shock_defs=[
            ("a1","Current productivity · A₁ (%)",-20.,20.,1.),
            ("a2","Future productivity · A₂ (%)",-20.,20.,1.),
            ("money","Money supply · Mˢ (%)",-20.,20.,1.),
            ("g","Government spending · G (%)",-20.,20.,1.),
            ("pi_e","Expected inflation · πᵉ (pp)",-3.,3.,.25),
            ("beta","Discount factor · β (%)",-10.,.2,.1),
        ]
        for key,label,low,high,step in shock_defs:
            st.session_state.shocks[key]=st.slider(label,min_value=low,max_value=high,
                value=float(max(low,min(high,st.session_state.shocks[key]))),step=step,key="shock_"+key)
        st.button("↺  Reset to Baseline",on_click=reset_shocks,use_container_width=True)
        with st.expander("Baseline parameters"):
            st.dataframe(pd.DataFrame([{"Parameter":key,"Value":round(value,6)} for key,value in asdict(baseline).items()]),
                hide_index=True,use_container_width=True)
    # Recompute after sidebar widgets have written their latest values.
    # Otherwise Streamlit would display the previous slider state for one run.
    try:
        par1=apply_shocks(baseline,st.session_state.shocks)
        eq1=solve(par1,reference_y=eq0.y)
        scenario_error=None
    except (ValueError,OverflowError,ZeroDivisionError) as exc:
        scenario_error=str(exc)
        par1=baseline
        eq1=eq0
    page_title("Main Model — IS–LM","Structural IS–LM + partially sticky prices","⌁")
    if scenario_error:
        st.error(scenario_error)
        st.info("Reset the shocks or reduce the magnitude to restore a feasible equilibrium.")
    a,b,c=st.columns(3,gap="medium")
    with a:kpi("Output (Y)",f"{eq1.y:.3f}",f"Baseline {eq0.y:.3f}   ·   Δ {eq1.y-eq0.y:+.3f}","▥")
    with b:kpi("Nominal interest (i)",f"{eq1.i*100:.2f}%",f"Baseline {eq0.i*100:.2f}%   ·   Δ {(eq1.i-eq0.i)*100:+.2f} pp","↗")
    with c:kpi("Price level (P)",f"{eq1.p*100:.2f}",f"Baseline {eq0.p*100:.2f}   ·   Δ {(eq1.p-eq0.p)*100:+.2f}","◇")
    left,right=st.columns(2,gap="medium")
    with left:
        with st.container(border=True):
            card_heading("IS–LM Diagram","Equilibrium in the goods and money markets",pill="IS–LM")
            st.plotly_chart(draw_is_lm(eq0,eq1,baseline,par1),use_container_width=True,config={"displayModeBar":False})
    with right:
        with st.container(border=True):
            card_heading("Phillips Curve · Price Level","Price adjustment and current economic activity",pill="PRICE LEVEL")
            st.plotly_chart(draw_pc(eq0,eq1,baseline,par1),use_container_width=True,config={"displayModeBar":False})
    st.markdown('<div class="boj-section">▥ &nbsp; Scenario Results</div>',unsafe_allow_html=True)
    a,b,c=st.columns(3,gap="medium")
    with a:kpi("Consumption (c₁)",f"{eq1.c1:.3f}",f"Baseline {eq0.c1:.3f} · Δ {eq1.c1-eq0.c1:+.3f}","◫")
    with b:kpi("Investment (K)",f"{eq1.k:.3f}",f"Baseline {eq0.k:.3f} · Δ {eq1.k-eq0.k:+.3f}","▥")
    with c:kpi("Labor (L)",f"{eq1.labor:.3f}",f"Baseline {eq0.labor:.3f} · Δ {eq1.labor-eq0.labor:+.3f}","♙")
    with st.expander("All equilibrium values and structural equations"):
        items=[("Output Y",eq0.y,eq1.y,"model units"),("Nominal interest i",eq0.i*100,eq1.i*100,"%"),
            ("Price level",eq0.p*100,eq1.p*100,"index"),("Investment K",eq0.k,eq1.k,"model units"),
            ("Consumption c₁",eq0.c1,eq1.c1,"model units"),("Consumption c₂",eq0.c2,eq1.c2,"model units"),
            ("Labor L",eq0.labor,eq1.labor,"share"),("Real interest r",eq0.r*100,eq1.r*100,"%")]
        st.dataframe(pd.DataFrame([{"Variable":name,"Baseline":round(x0,5),"Scenario":round(x1,5),"Change":round(x1-x0,5),"Unit":unit} for name,x0,x1,unit in items]),
            hide_index=True,use_container_width=True)
        st.latex(r"A_2F_2'(K)=1+r,\quad u'(c_1)=\beta(1+r)u'(c_2)")
        st.latex(r"Y_1=c_1+K+G,\quad c_2=\frac{A_2}{2}\sqrt K,\quad Y_1=A_1L")
        st.latex(r"\frac{M^S}{P}=\frac{\lambda Y_1}{1+i},\quad r=i-\pi^e")
        st.latex(r"P=\frac{\mu P^S}{1-(1-\mu)\frac{\eta}{\eta-1}\frac{\chi c_1}{A_1-Y_1}}")
        st.caption("Maximum baseline equation residual: " + f"{max(abs(v) for v in baseline_checks(baseline,eq0).values()):.2e}")
    st.markdown('''<div class="boj-note">Charting convention: LM holds each scenario’s equilibrium price fixed; PC holds the corresponding scenario’s investment/interest conditions fixed. Model equilibria are solved jointly. Current values are a temporary internally consistent demonstration, not calibrated Japanese estimates.</div>''',unsafe_allow_html=True)

else:
    page_title("Policy Response & Dynamic Simulation",
               "Compare dynamic adjustments with and without monetary or fiscal intervention", "▥")

    root = Path(__file__).parent
    master_path = root / "BOJ_Master_Dataset.csv"
    esri_path = root / "data" / "esri_investment_quarterly.csv"
    try:
        fitted_var = fit_four_var(str(master_path), str(esri_path))
    except (ValueError, OSError, KeyError, TypeError, np.linalg.LinAlgError) as exc:
        st.error(f"Could not estimate the four-variable VAR: {exc}")
        st.info("Ensure BOJ_Master_Dataset.csv is in the GitHub root and data/esri_investment_quarterly.csv is uploaded. The page will not display invented dynamic paths.")
        st.stop()

    active_shocks = {k:float(v) for k,v in st.session_state.shocks.items() if abs(float(v))>1e-9}
    st.markdown('<div class="boj-section">1 &nbsp; Initial Economic Shock</div>',unsafe_allow_html=True)
    with st.container(border=True):
        if active_shocks:
            readable={"a1":"Current productivity (A₁)","a2":"Future productivity (A₂)",
                      "money":"Money supply (Mˢ)","g":"Government spending (G)",
                      "pi_e":"Expected inflation (πᵉ)","beta":"Discount factor (β)"}
            st.markdown(" &nbsp; · &nbsp; ".join(f"**{readable[k]}: {v:+g}{' pp' if k=='pi_e' else '%'}**" for k,v in active_shocks.items()))
        else:
            st.info("No external shock is selected. Visit Main Model — IS–LM to move one or more shock sliders, then return here.")
        if st.button("Open Economic Shock Controls  →",key="policy_to_model"):
            st.session_state["_pending_nav"]="Main Model — IS–LM"
            st.rerun()

    st.markdown('<div class="boj-section">2 &nbsp; Policy Response</div>',unsafe_allow_html=True)
    with st.container(border=True):
        policy = st.radio("Policy scenario",
                          ["No additional intervention", "Monetary Policy — Inflation Targeting", "Fiscal Policy — Government Spending"],
                          horizontal=True,key="policy_mode")
        mode={"No additional intervention":"none",
              "Monetary Policy — Inflation Targeting":"monetary",
              "Fiscal Policy — Government Spending":"fiscal"}[policy]
        inflation_target=2.0
        strength="Standard"
        fiscal_change=5.0
        if mode=="monetary":
            a,b=st.columns([1.15,1],gap="large")
            with a:
                inflation_target=st.slider("Annual inflation target (%)",min_value=0.0,max_value=4.0,
                                            value=2.0,step=.25,key="policy_infl_target")
                st.caption("Reference BOJ target: 2% year-on-year CPI inflation. This is the target, not a manually selected rate change.")
            with b:
                strength=st.radio("Inflation-feedback strength",["Gradual","Standard","Strong"],
                                  horizontal=True,key="policy_strength")
                st.caption("Illustrative feedback coefficients: 10 / 25 / 40 bp per 1 pp inflation gap, capped at 25 bp TOTAL absolute interventions over the horizon; not BOJ estimates.")
        elif mode=="fiscal":
            fiscal_change=st.slider("Government spending change relative to shocked baseline (%)",
                                    min_value=-20.0,max_value=20.0,value=5.0,step=1.0,key="policy_fiscal_g")
            st.caption("Fiscal policy is modeled as a persistent change in G, solved through the structural equations; it is NOT a fiscal VAR IRF.")
        else:
            st.caption("No additional discretionary policy innovation after the external shock. Endogenous interest rates may still change.")

    st.markdown('<div class="boj-section">3 &nbsp; Dynamic Impact Comparison</div>',unsafe_allow_html=True)
    st.caption(f"Estimated VAR({fitted_var.lag}) · {fitted_var.nobs} quarterly observations · "
               f"{fitted_var.sample_start}–{fitted_var.sample_end} · "
               f"spectral radius {fitted_var.spectral_radius:.3f} · "
               "Y, P, K and i empirically propagated; L derived using L = Y/A₁.")
    productivity_path = st.radio("Productivity A₁ assumption after the shock",
        ["Permanent", "Impact quarter only"], horizontal=True,
        help="Controls labor reconstruction only. The VAR, not an arbitrary decay coefficient, determines the dynamics of Y, P, K and i.")
    horizon=st.select_slider("Forecast horizon (quarters)",options=list(range(4,41)),
                             value=20,key="policy_horizon")
    try:
        result=simulate(baseline,st.session_state.shocks,fitted_var,horizon=horizon,
                        policy=mode,inflation_target=inflation_target,
                        response_strength=strength,fiscal_change=fiscal_change,
                        productivity_path=productivity_path)
    except (ValueError,ZeroDivisionError,OverflowError,FloatingPointError,KeyError) as exc:
        st.error(f"Could not simulate the scenario: {exc}")
        st.info("Try reducing the initial shock or fiscal spending change.")
        st.stop()

    df0=result['no']
    df1=result['with']
    c1,c2,c3=st.columns(3,gap="medium")
    with c1:kpi("Horizon",f"{horizon} Q","Estimated 4-variable VAR: 0–40 Q","▦")
    with c2:kpi("GDP effect · no policy",f"{df0.Y.iloc[-1]:+.2f}%",f"At quarter {horizon}","↗")
    with c3:kpi("GDP effect · with policy",f"{df1.Y.iloc[-1]:+.2f}%",f"At quarter {horizon}","▥")

    for j in range(0,len(VARIABLES),2):
        columns=st.columns(2,gap="medium")
        for col,key in zip(columns,VARIABLES[j:j+2]):
            with col:
                with st.container(border=True):
                    card_heading(LABELS[key],UNITS[key],pill=key)
                    fig=go.Figure()
                    fig.add_hline(y=0,line_color="#bfcbd9",line_width=1,line_dash="dot")
                    fig.add_trace(go.Scatter(x=df0.horizon,y=df0[key],mode="lines",
                        line=dict(color="#94a3b8",width=2.5),name="No additional intervention"))
                    if mode!="none":
                        fig.add_trace(go.Scatter(x=df1.horizon,y=df1[key],mode="lines",
                            line=dict(color="#103866",width=3),name="With policy response"))
                    fig.update_layout(height=270,margin=dict(l=14,r=12,t=10,b=30),
                        paper_bgcolor="white",plot_bgcolor="white",font=dict(color="#334155"),
                        legend=dict(orientation="h",y=-.27,x=0,font=dict(size=10)),
                        xaxis=dict(title="Quarters after shock",dtick=2,showgrid=False),
                        yaxis=dict(title=UNITS[key],gridcolor="#edf2f7"),hovermode="x unified")
                    st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False},key=f"policy_chart_{key}")

    st.markdown('<div class="boj-section">4 &nbsp; Policy Comparison</div>',unsafe_allow_html=True)
    comparison=[]
    for key in VARIABLES:
        a=df0[key].to_numpy()
        b=df1[key].to_numpy()
        comparison.append({"Variable":LABELS[key],"Unit":UNITS[key],
            "No policy · final Q":round(float(a[-1]),4),
            "With policy · final Q":round(float(b[-1]),4),
            "Policy difference":round(float(b[-1]-a[-1]),4),
            "No policy · peak abs":round(float(a[np.argmax(np.abs(a))]),4),
            "With policy · peak abs":round(float(b[np.argmax(np.abs(b))]),4)})
    st.dataframe(pd.DataFrame(comparison),hide_index=True,use_container_width=True)
    if mode=="monetary":
        with st.expander("Endogenous monetary policy innovations (bp per quarter)"):
            st.dataframe(pd.DataFrame({"Quarter":range(horizon+1),
                "Monetary innovation (bp)":np.round(result['innovations_bp'],3)}),
                hide_index=True,use_container_width=True)
    export=pd.DataFrame({"Quarter":df0.horizon})
    for key in VARIABLES:
        export[f"{key}_no_policy"] = df0[key]
        export[f"{key}_with_policy"] = df1[key]
    st.download_button("Download scenario comparison (CSV)",export.to_csv(index=False).encode("utf-8"),
                       file_name="boj_policy_scenario_comparison.csv",mime="text/csv")

    st.warning("**Interpretation:** Japan's GDP growth, CPI inflation, real investment growth and policy rate "
        "are propagated by an estimated four-variable VAR. IS–LM equilibrium changes are mapped "
        "to the VAR impact state as a hybrid-model assumption, not identified structural shocks. "
        "Labor is derived from Y/A₁ under the selected productivity assumption. "
        "The policy rate innovation uses a Cholesky ordering (Y, inflation, K, i). "
        "Inflation targeting is an assumed feedback rule (at most 25bp cumulative absolute actions); "
        "fiscal intervention is a comparative-static change in G mapped into a VAR initial state, "
        "NOT an empirically identified fiscal-policy IRF. This simulator does not establish causal policy effects.")
    st.caption("Y, P and K display cumulative quarterly growth/inflation deviations; i is in percentage points. "
        "The inflation target refers to annual CPI, while the VAR inflation variable is quarterly. "
        "No arbitrary 0.80 decay parameter is used. The baseline IS–LM calibration is still a demonstration.")
