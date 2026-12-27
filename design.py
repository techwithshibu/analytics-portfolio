from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.express as px

ROOT=Path(__file__).parent
@st.cache_data
def read(name):
    return pd.read_csv(ROOT/(name+'.csv'))

def header(kicker,title,description,color):
    st.set_page_config(page_title=title,layout='wide')
    st.html(f"""<style>
    .stMainBlockContainer{{padding-top:3rem;max-width:1450px}}
    [data-testid=stMetric]{{border:1px solid #dfe5ee;border-radius:16px;background:white;padding:14px 18px}}
    h1,h2,h3{{letter-spacing:-.035em}}
    </style><div style="background:linear-gradient(108deg,#101d36,{color});padding:25px 30px;border-radius:18px;color:white">
    <div style="letter-spacing:2.5px;font-size:11px;font-weight:700">{kicker}</div>
    <div style="font-size:clamp(26px,3vw,40px);font-weight:750;letter-spacing:-1.5px">{title}</div>
    <div style="color:#e3f1ff;font-size:15px">{description}</div></div>""")

def cards(*pairs):
    for col,(label,value) in zip(st.columns(len(pairs)),pairs):
        col.metric(label,value)

def plot(fig,h=335):
    fig.update_layout(height=h,margin=dict(t=12,b=12,l=5,r=8),paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',legend=dict(orientation='h',y=-.24,title_text=''),
        colorway=['#086e76','#ed8747','#4756bf','#b64a77','#3c9f79'])
    st.plotly_chart(fig,width='stretch',theme=None,config={'displaylogo':False})

def table(data,name):
    st.dataframe(data,hide_index=True,width='stretch')
    st.download_button('Export '+name,data.to_csv(index=False).encode('utf-8-sig'),name+'.csv','text/csv')
