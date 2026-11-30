"""Bank of Japan | Macroeconomic Policy Simulator V6."""
from dataclasses import asdict
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from config import get_baseline, BASELINE_LABEL, BASELINE_PERIOD
from model import apply_shocks, solve, is_interest, lm_interest, price_level, investment, baseline_checks
from var_io import load_irf

st.set_page_config(page_title='BOJ | Macroeconomic Policy Simulator',page_icon='🏦',layout='wide',initial_sidebar_state='expanded')
st.markdown('''<style>
.block-container{padding-top:1.35rem;max-width:1500px}
h1{font-size:2.15rem!important;font-weight:750!important;letter-spacing:-.03em}
h2{font-size:1.35rem!important}
div[data-testid="stMetric"]{background:#f5f8fc;border:1px solid #e5eaf1;border-radius:12px;padding:14px}
[data-testid="stSidebar"]{background:#f8fafc}
div[data-testid="stSidebar"] h3{font-size:1rem}
</style>''',unsafe_allow_html=True)

COLOR_IS='#245eab'; COLOR_LM='#334155'; COLOR_PC='#087e8b'; COLOR_BASE='#94a3b8'


def style_fig(fig, height=420):
    fig.update_layout(height=height,template='plotly_white',margin=dict(l=18,r=18,t=35,b=26),
        paper_bgcolor='white',plot_bgcolor='white',font=dict(family='Arial',size=12,color='#334155'),
        legend=dict(orientation='h',y=-.22,x=0),hovermode='closest')
    fig.update_xaxes(showline=True,linecolor='#cbd5e1',gridcolor='#eef2f7',zeroline=False)
    fig.update_yaxes(showline=True,linecolor='#cbd5e1',gridcolor='#eef2f7',zeroline=False)
    return fig


def draw_is_lm(base, after, bpar, apar):
    yl=min(base.y,after.y); yh=max(base.y,after.y)
    span=max(.14,(yh-yl)*3.4,yl*.26)
    low=max(max(bpar.g,apar.g)+1e-5,yl-span/2)
    high=min(min(bpar.a1,apar.a1)*.985,yh+span/2)
    if high<=low: high=low+.05
    ys=np.linspace(low,high,340)
    fig=go.Figure()
    for par,eq,tag,dash,opacity in [(bpar,base,'Baseline','dash',.65),(apar,after,'Scenario','solid',1.)]:
        is_vals=np.array([is_interest(y,par) for y in ys])*100
        lm_vals=np.array([lm_interest(y,eq.p,par) for y in ys])*100
        if np.isfinite(is_vals).any():
            fig.add_trace(go.Scatter(x=ys,y=is_vals,mode='lines',name='IS · '+tag,line=dict(color=COLOR_IS,width=2.5,dash=dash),opacity=opacity))
        fig.add_trace(go.Scatter(x=ys,y=lm_vals,mode='lines',name='LM · '+tag,line=dict(color=COLOR_LM,width=2.5,dash=dash),opacity=opacity))
    for eq,label,col in [(base,'E₀',COLOR_BASE),(after,'E₁','#14805f')]:
        fig.add_trace(go.Scatter(x=[eq.y],y=[eq.i*100],mode='markers+text',name=label,
            marker=dict(size=11,color=col,line=dict(color='white',width=1)),text=[label],textposition='top right',showlegend=False))
    rate_min=min(base.i,after.i)*100; rate_max=max(base.i,after.i)*100
    band=max(2.0,(rate_max-rate_min)*2.7)
    fig.update_yaxes(range=[rate_min-band,rate_max+band],title='Nominal interest rate i (%)')
    fig.update_xaxes(title='Current output Y (model units)')
    return style_fig(fig)


def draw_pc(base,after,bpar,apar):
    yl=min(base.y,after.y); yh=max(base.y,after.y)
    low=max(max(bpar.g,apar.g)+1e-4,yl-max(.08,(yh-yl)*1.1))
    high=min(min(bpar.a1,apar.a1)*.98,yh+max(.08,(yh-yl)*1.1))
    ys=np.linspace(low,high,330)
    fig=go.Figure()
    for par,eq,tag,dash,op in [(bpar,base,'Baseline','dash',.65),(apar,after,'Scenario','solid',1.)]:
        vals=np.array([price_level(float(y),eq.i,par) for y in ys],dtype=float)
        vals[~np.isfinite(vals)]=np.nan
        vals[(vals<0.1)|(vals>max(3.0,base.p*3,after.p*3))]=np.nan
        fig.add_trace(go.Scatter(x=ys,y=vals*100,mode='lines',name='PC · '+tag,
            line=dict(color=COLOR_PC,width=2.7,dash=dash),opacity=op))
    for eq,label,col in [(base,'E₀',COLOR_BASE),(after,'E₁','#14805f')]:
        fig.add_trace(go.Scatter(x=[eq.y],y=[eq.p*100],mode='markers+text',name=label,
            marker=dict(size=11,color=col,line=dict(color='white',width=1)),text=[label],textposition='top right',showlegend=False))
    vals=[base.p*100,after.p*100]
    band=max(5,(max(vals)-min(vals))*2.8)
    fig.update_yaxes(range=[min(vals)-band,max(vals)+band],title='Price level (index, P₀ = 100)')
    fig.update_xaxes(title='Current output Y (model units)')
    return style_fig(fig)


def title(subtitle):
    st.title('🏛️ BOJ Macroeconomic Policy Simulator')
    st.caption('Bank of Japan · ECON 9503 · '+subtitle)

baseline=get_baseline()
if 'shocks' not in st.session_state:
    st.session_state.shocks={'a1':0.0,'a2':0.0,'money':0.0,'g':0.0,'pi_e':0.0,'beta':0.0}

def reset_shocks():
    for key in st.session_state.shocks:
        st.session_state.shocks[key] = 0.0
        st.session_state['shock_'+key] = 0.0

with st.sidebar:
    st.markdown('### Navigation')
    page=st.radio('Page',['Main Model — IS–LM','VAR — Impulse Response Analysis'],label_visibility='collapsed')
    st.divider()

if page.startswith('Main'):
    title('Structural IS–LM + partially sticky prices')
    with st.sidebar:
        st.markdown('### Economic Shock Controls')
        st.caption('Changes relative to the saved baseline')
        defs=[('a1','Current productivity · A₁ (%)',-20.,20.,1.),
              ('a2','Future productivity · A₂ (%)',-20.,20.,1.),
              ('money','Money supply · Mˢ (%)',-20.,20.,1.),
              ('g','Government spending · G (%)',-20.,20.,1.),
              ('pi_e','Expected inflation · πᵉ (pp)',-3.,3.,.25),
              ('beta','Discount factor · β (%)',-10.,.2,.1)]
        for key,label,mn,mx,step in defs:
            current=st.session_state.shocks[key]
            st.session_state.shocks[key]=st.slider(label,min_value=mn,max_value=mx,
                value=float(max(mn,min(mx,current))),step=step,key='shock_'+key)
        st.button('↺ Reset to Baseline',use_container_width=True,on_click=reset_shocks)
        with st.expander('Baseline parameters'):
            st.caption('Values used by the numerical model')
            st.dataframe(pd.DataFrame([{'parameter':key,'value':round(val,6)} for key,val in asdict(baseline).items()]),
                         hide_index=True,use_container_width=True)

    st.caption('**'+BASELINE_LABEL+'** · '+BASELINE_PERIOD)
    try:
        eq0=solve(baseline)
        shockp=apply_shocks(baseline,st.session_state.shocks)
        eq1=solve(shockp,reference_y=eq0.y)
    except (ValueError,ZeroDivisionError,OverflowError) as err:
        st.error(str(err))
        st.info('Reset the shock sliders or use smaller changes to restore a feasible equilibrium.')
        st.stop()

    labels=[('Output (Y)',eq1.y,eq0.y,'',3),('Nominal interest (i)',eq1.i*100,eq0.i*100,'%',2),
            ('Price level (P)',eq1.p*100,eq0.p*100,'',2)]
    mcols=st.columns(3)
    for slot,(name,new,old,suffix,n) in zip(mcols,labels):
        delta=new-old
        dunit=' pp' if suffix=='%' else ''
        slot.metric(name,f'{new:.{n}f}{suffix}',f'{delta:+.{n}f}{dunit}',delta_color='off')
    left,right=st.columns(2,gap='large')
    with left:
        st.subheader('IS–LM Diagram')
        st.plotly_chart(draw_is_lm(eq0,eq1,baseline,shockp),use_container_width=True)
    with right:
        st.subheader('Phillips Curve · Price Level')
        st.plotly_chart(draw_pc(eq0,eq1,baseline,shockp),use_container_width=True)
    st.caption('LM curves hold the corresponding equilibrium price level fixed. PC curves hold the corresponding equilibrium investment/interest-rate conditions fixed. Each displayed equilibrium is solved jointly from all structural conditions.')
    st.subheader('Equilibrium Results')
    table=[]
    for name,x0,x1,unit in [('Output Y',eq0.y,eq1.y,'model units'),
          ('Nominal interest i',eq0.i*100,eq1.i*100,'%'),('Price level',eq0.p*100,eq1.p*100,'index'),
          ('Investment K',eq0.k,eq1.k,'model units'),('Current consumption c₁',eq0.c1,eq1.c1,'model units'),
          ('Future consumption c₂',eq0.c2,eq1.c2,'model units'),('Labor L',eq0.labor,eq1.labor,'share'),
          ('Real interest r',eq0.r*100,eq1.r*100,'%')]:
        table.append({'Variable':name,'Baseline':round(x0,5),'Scenario':round(x1,5),'Change':round(x1-x0,5),'Unit':unit})
    st.dataframe(pd.DataFrame(table),hide_index=True,use_container_width=True)
    with st.expander('Structural equations and consistency checks'):
        st.latex(r"A_2 F_2'(K)=1+r,\quad u'(c_1)=\beta(1+r)u'(c_2)")
        st.latex(r"Y_1=c_1+K+G,\quad c_2=\frac{A_2}{2}\sqrt K,\quad Y_1=A_1 L")
        st.latex(r"\frac{M^S}{P}=\frac{\lambda Y_1}{1+i},\quad r=i-\pi^e")
        st.latex(r"P=\frac{\mu P^S}{1-(1-\mu)\frac{\eta}{\eta-1}\frac{\chi c_1}{A_1-Y_1}}")
        st.caption('Max absolute baseline residual: '+f"{max(abs(v) for v in baseline_checks(baseline,eq0).values()):.2e}")
        st.caption('The course price-setting relationship is extended here to endogenous investment and government purchases.')
else:
    title('Empirical VAR · impulse responses')
    with st.sidebar:
        st.markdown('### VAR Controls')
        uploaded=st.file_uploader('IRF results (CSV)',type='csv')
    local_path=Path(__file__).parent/'data'/'irf_results.csv'
    source=uploaded if uploaded is not None else (local_path if local_path.exists() else None)
    if source is None:
        st.subheader('Impulse Response Functions')
        st.info('Awaiting Member 5’s estimated VAR results. Upload a CSV in the sidebar or place `data/irf_results.csv` in the project to populate the charts.')
        st.markdown('**Expected CSV columns:** `shock`, `horizon`, `variable`, `response`, `lower`, `upper`.')
        st.markdown('One row per shock × horizon × response variable. Confidence bounds must use the same units as responses.')
        st.code('shock,horizon,variable,response,lower,upper\nMonetary tightening,0,Output,...,...,...',language='text')
    else:
        try:
            data=load_irf(source)
        except (ValueError,TypeError,KeyError) as err:
            st.error(f'Unable to load VAR results: {err}')
            st.stop()
        shocks=sorted(data.shock.unique())
        with st.sidebar:
            shock=st.selectbox('Shock type',shocks)
            subset=data[data.shock==shock]
            max_h=int(subset.horizon.max())
            horizon=st.slider('Response horizon',0,max_h,max_h) if max_h>0 else 0
            st.caption('Shock identification and units must be documented by Member 5.')
        subset=data[(data.shock==shock)&(data.horizon<=horizon)]
        st.subheader('Impulse Response Functions')
        cols=st.columns(2)
        variables=sorted(subset.variable.unique())
        for idx,var in enumerate(variables):
            df=subset[subset.variable==var].sort_values('horizon')
            x=df.horizon.to_list()
            fig=go.Figure()
            fig.add_trace(go.Scatter(x=x+x[::-1],y=df.upper.to_list()+df.lower.to_list()[::-1],
                fill='toself',fillcolor='rgba(36,94,171,.15)',line=dict(color='rgba(0,0,0,0)'),
                hoverinfo='skip',name='Confidence interval'))
            fig.add_trace(go.Scatter(x=x,y=df.response,mode='lines+markers',line=dict(color=COLOR_IS,width=2.5),
                marker=dict(size=4),name='Impulse response'))
            fig.add_hline(y=0,line_dash='dash',line_color='#94a3b8')
            fig.update_layout(title=var)
            fig.update_xaxes(title='Horizon (periods)')
            fig.update_yaxes(title='Response (units supplied by Member 5)')
            with cols[idx%2]:
                st.plotly_chart(style_fig(fig,350),use_container_width=True)
        st.caption('IRFs describe identified shock responses, conditional on no additional unexpected shocks. They are not mechanically the path to the IS–LM equilibrium.')
        st.download_button('Download selected IRF data',subset.to_csv(index=False).encode(),
                           file_name='boj_irf_selected.csv',mime='text/csv')
