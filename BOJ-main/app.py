"""BOJ Macroeconomic Policy Simulator.

Layout: Home / Structural IS-LM / Policy Response & Dynamic Simulation. Economics, baseline configuration and IRF loading are kept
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
from policy_simulation import simulate, load_monetary_irfs, VARIABLES, LABELS, UNITS, DECAY

st.set_page_config(
    page_title="BOJ | Macroeconomic Policy Simulator",
    page_icon="🏛️", layout="wide", initial_sidebar_state="expanded",
)

import theme
from theme import CHART

# Chart colours come from theme.py (Western Purple palette).
GRID=CHART["grid"]

st.markdown("<style>"+theme.css()+"</style>", unsafe_allow_html=True)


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


# Readable hover boxes: opaque white, navy border, larger dark text.
HOVERLABEL=dict(bgcolor=CHART["hover_bg"],bordercolor=CHART["hover_border"],
                font=dict(family="Segoe UI, Arial",size=14,color=CHART["hover_text"]),
                align="left",namelength=-1)

# Interactive toolbar for the two main diagrams: zoom, pan, reset, save image.
ZOOM_CONFIG={"displayModeBar":True,"displaylogo":False,"scrollZoom":True,
             "doubleClick":"reset",
             "modeBarButtonsToRemove":["select2d","lasso2d","autoScale2d"],
             "toImageButtonOptions":{"format":"png","scale":2}}
ZOOM_HINT="Drag to zoom · scroll wheel to zoom · shift-drag to pan · double-click to reset"


def fig_style(fig, height=340, mini=False):
    fig.update_layout(
        height=height, template="plotly_white", paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
        margin=dict(l=48 if not mini else 27,r=14,t=28 if not mini else 15,b=46 if not mini else 24),
        font=dict(family="Segoe UI, Arial",size=11 if not mini else 9,color=CHART["text"]),
        showlegend=not mini, legend=dict(orientation="h",x=0.0,y=-.27,font=dict(size=10)),
        hovermode="x unified",hoverlabel=HOVERLABEL,
        dragmode="zoom" if not mini else False,
    )
    fig.update_xaxes(showline=True,linecolor=CHART["axis"],gridcolor=GRID,zeroline=False,ticks="outside",tickcolor=CHART["tick"])
    fig.update_yaxes(showline=True,linecolor=CHART["axis"],gridcolor=GRID,zeroline=False,ticks="outside",tickcolor=CHART["tick"])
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
    for eq,name,color in [(base,"E₀",CHART["marker_base"])]+([] if same else [(scen,"E₁",CHART["marker_scenario"])]):
        yval=(eq.p*100 if price else eq.i*100)
        fig.add_trace(go.Scatter(x=[eq.y],y=[yval],mode="markers+text",name=name,
            marker=dict(color=color,size=11,line=dict(color="white",width=1.5)),text=[name],
            textposition="top right",showlegend=False,hovertemplate=f"<b>{name} equilibrium</b><br>Y = %{{x:.4f}}<br>{'Price level' if price else 'Interest rate'} = %{{y:.3f}}{'' if price else '%'}<extra></extra>"))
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
        fig.add_trace(go.Scatter(x=xs,y=iv,name="IS · "+label,mode="lines",line=dict(color=CHART["is_curve"],width=2.8,dash=dash),opacity=opacity))
        fig.add_trace(go.Scatter(x=xs,y=lv,name="LM · "+label,mode="lines",line=dict(color=CHART["lm_curve"],width=2.8,dash=dash),opacity=opacity))
    equilibrium_markers(fig,base,scen)
    fig.update_xaxes(title=None if mini else "Current output Y (model units)",hoverformat=".4f")
    fig.update_yaxes(title=None if mini else "Nominal interest rate i (%)",hoverformat=".3f")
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
        fig.add_trace(go.Scatter(x=xs,y=vals,name="PC · "+label,mode="lines",line=dict(color=CHART["pc_curve"],width=2.8,dash=dash),opacity=opacity))
    equilibrium_markers(fig,base,scen,price=True)
    levels=[base.p*100,scen.p*100];pad=max(5,abs(levels[1]-levels[0])*2.8)
    fig.update_yaxes(range=[min(levels)-pad,max(levels)+pad],title=None if mini else "Price level (baseline index = 100)")
    fig.update_xaxes(title=None if mini else "Current output Y (model units)",hoverformat=".4f")
    fig.update_yaxes(hoverformat=".2f")
    return fig_style(fig,220 if mini else 360,mini=mini)


baseline=get_baseline()
if "shocks" not in st.session_state:
    st.session_state.shocks={"a1":0.,"a2":0.,"money":0.,"g":0.,"pi_e":0.,"beta":baseline.beta}


def reset_shocks():
    for key in st.session_state.shocks:
        # beta is a level (baseline 0.9975); every other shock is a change from zero.
        reset_value=baseline.beta if key=="beta" else 0.0
        st.session_state.shocks[key]=reset_value
        st.session_state["shock_"+key]=reset_value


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
    st.markdown('''<div class="boj-hero">
        <div class="boj-eyebrow">Welcome</div>
        <div class="boj-hero-title">How does Japan’s economy respond to shocks and policy?</div>
        <div class="boj-hero-text">This simulator pairs a two-period IS–LM model with partially sticky prices and
        empirical evidence from a vector autoregression (VAR) on Japanese data. Change productivity, the money supply,
        government spending, inflation expectations or the discount factor and watch output, interest rates and prices
        adjust. Then compare how monetary and fiscal policy responses could play out over the following quarters.</div>
        </div>''',unsafe_allow_html=True)

    st.markdown('<div class="boj-section">Where would you like to start?</div>',unsafe_allow_html=True)
    nav_left,nav_right=st.columns(2,gap="medium")
    with nav_left:
        with st.container(border=True):
            st.markdown('''<span class="boj-pill">EXPLORE</span>
                <div class="boj-nav-title">Main Model — IS–LM</div>
                <div class="boj-nav-tag">Shock the economy and see where the new equilibrium lands.</div>
                <ul class="boj-nav-list">
                <li>Six shock controls, including productivity, money and spending</li>
                <li>IS–LM and Phillips-curve diagrams you can zoom into</li>
                <li>Output, interest, prices, consumption, investment and labor</li></ul>''',unsafe_allow_html=True)
            if st.button("Open IS–LM Simulator  →",use_container_width=True,type="primary",key="home_model"):
                st.session_state["_pending_nav"]="Main Model — IS–LM"
                st.rerun()
    with nav_right:
        with st.container(border=True):
            st.markdown('''<span class="boj-pill">COMPARE</span>
                <div class="boj-nav-title">Policy Response &amp; Dynamic Simulation</div>
                <div class="boj-nav-tag">See how a shock unfolds over time, with and without a policy response.</div>
                <ul class="boj-nav-list">
                <li>Choose no intervention, a monetary rule or a fiscal change</li>
                <li>12-quarter paths for five key variables</li>
                <li>Uses your IS–LM shocks; results download as CSV</li></ul>''',unsafe_allow_html=True)
            if st.button("Open Policy Simulator  →",use_container_width=True,type="primary",key="home_var"):
                st.session_state["_pending_nav"]="Policy Response & Dynamic Simulation"
                st.rerun()

    st.markdown('<div class="boj-section">How it works</div>',unsafe_allow_html=True)
    s1,s2,s3=st.columns(3,gap="medium")
    steps=[("1","Set a shock","Use the sliders in the IS–LM simulator to change productivity, money, spending, expectations or patience (β)."),
           ("2","Read the new equilibrium","Compare the scenario with the baseline in the diagrams and the Scenario Results panel."),
           ("3","Test a policy response","Open the policy simulator to see how the same shock evolves with a monetary or fiscal response.")]
    for col,(num,title,text) in zip((s1,s2,s3),steps):
        with col:
            st.markdown(f'<div class="boj-step"><div class="boj-step-num">{num}</div><div class="boj-step-title">{title}</div><div class="boj-step-text">{text}</div></div>',unsafe_allow_html=True)

    st.markdown('<div class="boj-section">Baseline at a glance</div>',unsafe_allow_html=True)
    a,b,c=st.columns(3,gap="medium")
    with a:kpi("Output (Y)",f"{eq0.y:.3f}","Model units","↗")
    with b:kpi("Nominal interest (i)",f"{eq0.i*100:.2f}%","Baseline interest rate","▥")
    with c:kpi("Price level (P)",f"{eq0.p*100:.2f}","Normalized price index","◇")
    st.markdown(f'<div class="boj-note">{html.escape(BASELINE_LABEL)} · {html.escape(BASELINE_PERIOD)}</div>',unsafe_allow_html=True)

elif page.startswith("Main"):
    with st.sidebar:
        st.markdown('<div class="boj-side-title">☷ &nbsp; Economic Shock Controls</div>',unsafe_allow_html=True)
        shock_defs=[
            ("a1","Current productivity · A₁ (%)",-20.,20.,1.),
            ("a2","Future productivity · A₂ (%)",-20.,20.,1.),
            ("money","Money supply · Mˢ (%)",-20.,20.,1.),
            ("g","Government spending · G (%)",-20.,20.,1.),
            ("pi_e","Expected inflation · πᵉ (pp)",-3.,3.,.25),
            ("beta","Discount factor · β (level)",0.90,1.00,.0005),
        ]
        for key,label,low,high,step in shock_defs:
            extra={"format":"%.4f"} if key=="beta" else {}
            st.session_state.shocks[key]=st.slider(label,min_value=low,max_value=high,
                value=float(max(low,min(high,st.session_state.shocks[key]))),step=step,key="shock_"+key,**extra)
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
    left,right=st.columns(2,gap="medium")
    with left:
        with st.container(border=True):
            card_heading("IS–LM Diagram","Equilibrium in the goods and money markets",pill="IS–LM")
            st.plotly_chart(draw_is_lm(eq0,eq1,baseline,par1),use_container_width=True,config=ZOOM_CONFIG)
            st.caption(ZOOM_HINT)
    with right:
        with st.container(border=True):
            card_heading("Phillips Curve · Price Level","Price adjustment and current economic activity",pill="PRICE LEVEL")
            st.plotly_chart(draw_pc(eq0,eq1,baseline,par1),use_container_width=True,config=ZOOM_CONFIG)
            st.caption(ZOOM_HINT)
    st.markdown('<div class="boj-section">▥ &nbsp; Scenario Results</div>',unsafe_allow_html=True)
    a,b,c=st.columns(3,gap="medium")
    with a:kpi("Output (Y)",f"{eq1.y:.3f}",f"Baseline {eq0.y:.3f}   ·   Δ {eq1.y-eq0.y:+.3f}","▥")
    with b:kpi("Nominal interest (i)",f"{eq1.i*100:.2f}%",f"Baseline {eq0.i*100:.2f}%   ·   Δ {(eq1.i-eq0.i)*100:+.2f} pp","↗")
    with c:kpi("Price level (P)",f"{eq1.p*100:.2f}",f"Baseline {eq0.p*100:.2f}   ·   Δ {(eq1.p-eq0.p)*100:+.2f}","◇")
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
    st.markdown('''<div class="boj-note">Charting convention: LM holds each scenario’s equilibrium price fixed; PC holds the corresponding scenario’s investment/interest conditions fixed. Model equilibria are solved jointly. The baseline is calibrated to 2026 Q1 Japanese data; β, η, μ and available hours are model assumptions. This is a teaching model, not a fully estimated DSGE.</div>''',unsafe_allow_html=True)

else:
    page_title("Policy Response & Dynamic Simulation",
               "Compare dynamic adjustments with and without monetary or fiscal intervention", "▥")

    path = Path(__file__).parent / "data" / "irf_results.csv"
    try:
        monetary_irfs = load_monetary_irfs(path)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        st.error(f"Monetary IRF results are unavailable: {exc}")
        st.info("The original project must provide data/irf_results.csv with GDP, inflation, and policy-rate responses.")
        st.stop()

    # beta is "active" when it differs from the baseline level; the rest when nonzero.
    active_shocks = {k:float(v) for k,v in st.session_state.shocks.items()
                     if abs(float(v)-(baseline.beta if k=="beta" else 0.0))>1e-9}
    st.markdown('<div class="boj-section">1 &nbsp; Initial Economic Shock</div>',unsafe_allow_html=True)
    with st.container(border=True):
        if active_shocks:
            readable={"a1":"Current productivity (A₁)","a2":"Future productivity (A₂)",
                      "money":"Money supply (Mˢ)","g":"Government spending (G)",
                      "pi_e":"Expected inflation (πᵉ)","beta":"Discount factor (β)"}
            def shock_text(k,v):
                if k=="beta": return f"**{readable[k]}: {v:.4f}** (baseline {baseline.beta:.4f})"
                return f"**{readable[k]}: {v:+g}{' pp' if k=='pi_e' else '%'}**"
            st.markdown(" &nbsp; · &nbsp; ".join(shock_text(k,v) for k,v in active_shocks.items()))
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
    horizon=st.select_slider("Forecast horizon (quarters)",options=list(range(4,monetary_irfs['horizon']+1)),
                             value=min(12,monetary_irfs['horizon']),key="policy_horizon")
    try:
        result=simulate(baseline,st.session_state.shocks,monetary_irfs,horizon=horizon,
                        policy=mode,inflation_target=inflation_target,
                        response_strength=strength,fiscal_change=fiscal_change)
    except (ValueError,ZeroDivisionError,OverflowError,FloatingPointError,KeyError) as exc:
        st.error(f"Could not simulate the scenario: {exc}")
        st.info("Try reducing the initial shock or fiscal spending change.")
        st.stop()

    df0=result['no']
    df1=result['with']
    c1,c2,c3=st.columns(3,gap="medium")
    with c1:kpi("Horizon",f"{horizon} Q","Available empirical monetary IRF: 0–12 Q","▦")
    with c2:kpi("GDP effect · no policy",f"{df0.Y.iloc[-1]:+.2f}%",f"At quarter {horizon}","↗")
    with c3:kpi("GDP effect · with policy",f"{df1.Y.iloc[-1]:+.2f}%",f"At quarter {horizon}","▥")

    for j in range(0,len(VARIABLES),2):
        columns=st.columns(2,gap="medium")
        for col,key in zip(columns,VARIABLES[j:j+2]):
            with col:
                with st.container(border=True):
                    card_heading(LABELS[key],UNITS[key],pill=key)
                    fig=go.Figure()
                    fig.add_hline(y=0,line_color=CHART["policy_zero"],line_width=1,line_dash="dot")
                    fig.add_trace(go.Scatter(x=df0.horizon,y=df0[key],mode="lines",
                        line=dict(color=CHART["no_policy"],width=2.5),name="No additional intervention"))
                    if mode!="none":
                        fig.add_trace(go.Scatter(x=df1.horizon,y=df1[key],mode="lines",
                            line=dict(color=CHART["with_policy"],width=3),name="With policy response"))
                    fig.update_layout(height=270,margin=dict(l=14,r=12,t=10,b=30),
                        paper_bgcolor="white",plot_bgcolor="white",font=dict(color=CHART["policy_text"]),
                        legend=dict(orientation="h",y=-.27,x=0,font=dict(size=10)),
                        xaxis=dict(title="Quarters after shock",dtick=2,showgrid=False),
                        yaxis=dict(title=UNITS[key],gridcolor=CHART["policy_grid"],hoverformat=".3f"),
                        hovermode="x unified",hoverlabel=HOVERLABEL)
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

    st.warning("**Research status — hybrid illustrative scenario, NOT a fully estimated five-variable VAR.** "
        "The uploaded dataset provides only a 3-variable 5bp monetary-policy IRF, with no fitted VAR coefficient matrices. "
        "The initial shock is propagated through a sequence of IS–LM comparative-static solutions using an "
        f"assumed {DECAY:.2f} quarterly shock-persistence factor (not estimated). "
        "Monetary policy effects on Y, P and i use Stefani's empirical IRF via superposition, "
        "with a hypothetical inflation-feedback rule. L and K are reconstructed from structural identities. "
        "Fiscal policy effects are structural comparative statics, not estimated fiscal-policy IRFs. "
        "This comparison is not evidence that an identified policy would causally deliver the displayed outcomes.")
    st.caption("Quarterly VAR inflation responses are cumulated to price-level deviations. "
        "GDP growth responses were already cumulated in the supplied CSV. "
        "Annual inflation deviations used by the feedback rule are inferred from the modeled price path "
        "relative to an assumed 2% baseline CPI inflation. No implementation-delay control is used; "
        "the response starts in the impact quarter. Maximum horizon follows the 12-quarter supplied IRFs. "
        "The baseline is calibrated to 2026 Q1 Japanese data; β, η, μ and available hours are assumptions.")
