import streamlit as st
from html import escape
import pandas as pd
from model import load, METRICS, BASE, ROOT
from pulse_charts import atlas, trend, fmt

st.set_page_config(page_title='PhonePe · Pulse Atlas',layout='wide',page_icon='🟣')
st.html("""<style>
.stMainBlockContainer{padding:2.6rem 4% 3rem;max-width:1550px}
header[data-testid=stHeader]{background:transparent;height:2rem}
[data-testid=stVerticalBlock]:has(>div>div>div>div>h4),.st-key-mapcard,.st-key-leaders,.st-key-history{background:white;border-radius:18px!important}
[data-testid=stMetric]{background:white;border:1px solid #e6e4f3;border-radius:16px;padding:13px 19px}
[data-testid=stMetricValue]{font-weight:650;letter-spacing:-1px}
.brand{display:flex;align-items:center;gap:14px;font-weight:760;font-size:26px;letter-spacing:-1px}
.mark{background:linear-gradient(135deg,#8953ef,#421392);padding:6px 13px;border-radius:14px;color:white}
.tag{margin-left:auto;color:#685b88;letter-spacing:1.7px;font-size:11px}
.rank{display:flex;gap:11px;align-items:center;font-size:14px;margin:11px 0}
.track{background:#f0ecfa;border-radius:6px;height:6px;margin-top:6px}
.bar{height:100%;border-radius:6px;background:linear-gradient(90deg,#6934da,#a38afc)}
.num{color:#827899;font-size:12px}
@media(max-width:700px){.tag{display:none}.brand{font-size:21px}}
</style>""")
st.html('<div class="brand"><span class="mark">पे</span>PhonePe <span style="color:#7452c8">Pulse Atlas</span><span class="tag">INDIA &nbsp; / &nbsp; 2018 – 2022</span></div>')

@st.cache_data
def dataset(stamp):
    return load()

states,india,districts,categories,brands=dataset(tuple(f.stat().st_mtime_ns for f in sorted(ROOT.glob('*_*.csv'))))
a,b,c,e=st.columns([1.3,2,1.7,1.15])
period=a.selectbox('Quarter',india.Period.tolist()[::-1])
focus=b.selectbox('Explore a state or territory',['All India']+sorted(states.State.unique()))
metric=c.selectbox('Geographic metric',METRICS)
mode=e.selectbox('Map view',['3D relief','2D map'])
national=focus=='All India'
history=india if national else states[states.State==focus]
row=history[history.Period==period].iloc[0]
snapshot=states[states.Period==period]

def subset(df):
    now=df[df.Period==period]
    return now if national else now[now.State==focus]

for box,key,label in zip(st.columns(4),BASE+['Average payment'],['Transactions','Payment value','Registered users','Average payment']):
    delta=row[key+' YoY']
    box.metric(label,fmt(row[key],key),None if pd.isna(delta) else f'{delta:+.1f}% YoY',help=f'{focus} · {period} · {row[key]:,.2f}')
page=st.segmented_control('Workspace',['Geography','Districts','Payments','Devices','Data & methods'],default='Geography',label_visibility='collapsed') or 'Geography'

def plot(fig):
    st.plotly_chart(fig,theme=None,width='stretch',config={'displaylogo':False,'scrollZoom':False})

def ranks(df,label,key,n):
    data=df.dropna(subset=[key]).nlargest(n,key)
    if data.empty:
        st.info('No comparison is available for this period.')
        return
    largest=max(data[key].abs().max(),.00001)
    lines=[]
    for i,(_,r) in enumerate(data.iterrows(),1):
        size=max(.5,100*abs(r[key])/largest)
        color='background:#df6250' if r[key]<0 else ('background:#00a797' if r[label]==focus else '')
        lines.append(f"""<div class="rank"><span class="num">{i:02}</span><div style="flex:1">{escape(str(r[label]))}
        <div class="track"><div class="bar" style="width:{size}%;{color}"></div></div></div><b>{fmt(r[key],key)}</b></div>""")
    st.html(''.join(lines))

def export(df,name):
    st.download_button('Download CSV',df.to_csv(index=False).encode('utf-8-sig'),name+'.csv','text/csv')
    st.dataframe(df,hide_index=True,width='stretch')

if page=='Geography':
    left,right=st.columns([1.35,1])
    with left.container(border=True,key="mapcard"):
        st.markdown('#### India · '+metric)
        if snapshot[metric].isna().all():
            st.info('Year-over-year comparisons start in 2019. Choose a later quarter or another metric.')
        else:
            plot(atlas(snapshot,metric,focus,mode=='2D map'))
            lo,hi=snapshot[metric].min(),snapshot[metric].max()
            st.html(f'<div style="display:flex;gap:12px;align-items:center;font-size:13px">{fmt(lo,metric)}<div style="height:8px;flex:1;background:linear-gradient(90deg,#dcd5ff,#8052ed,#301075);border-radius:8px"></div>{fmt(hi,metric)}</div>')
            st.caption(('Drag to rotate · Hover for values' if mode=='3D relief' else 'Hover for values')+' · © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)'+(' · Teal marks selection' if not national else ''))
    with right.container(border=True,key="leaders"):
        st.markdown('#### Leading states & territories')
        st.caption(f'{metric}  /  {period}  ·  National ranking')
        ranks(snapshot,'State',metric,10)
    with st.container(border=True,key='history'):
        st.markdown(f'#### {focus} · {metric}')
        st.caption('All 20 quarters · The larger point marks your selection. Shares use India as the denominator.')
        plot(trend(history,metric,period))
    with st.expander('State comparison table'):
        export(snapshot,'states')
elif page=='Districts':
    d=subset(districts).copy()
    x,y=st.columns(2)
    listing=x.selectbox('District coverage',['All districts','Top Transactions','Top Users'])
    limit=y.selectbox('Show leaders',[10,5,15,20])
    if listing!='All districts': d=d[d[listing]]
    d['Place']=d.District+(' · '+d.State if national else '')
    with st.container(border=True):
        st.markdown(f'#### {focus} · {metric}')
        st.caption('Top lists follow the supplied state-level rankings. Shares are national. Missing transaction records stay blank.')
        ranks(d,'Place',metric,limit)
    place=st.selectbox('District history',d.sort_values(metric,ascending=False).Place)
    selected=d[d.Place==place].iloc[0]
    plot(trend(districts[(districts.State==selected.State)&(districts.District==selected.District)],metric,period))
    export(d.sort_values(metric,ascending=False),'districts')
elif page in ['Payments','Devices']:
    payments=page=='Payments'
    dim='Category' if payments else 'Brand'
    df=subset(categories if payments else brands)
    if df.empty:
        st.info('Brand reporting ends in 2022 Q1. Choose that quarter or earlier to explore devices.')
    else:
        keys=BASE[:2] if payments else ['Devices']
        summary=df.groupby(dim)[keys].sum().reset_index()
        key=st.selectbox('Payment measure',keys) if payments else 'Devices'
        summary['Share (%)']=100*summary[key]/summary[key].sum()
        if payments: summary['Average payment']=summary.Value/summary.Transactions
        with st.container(border=True):
            st.markdown(f'#### {focus} · '+(key if payments else 'Registered users by device brand'))
            st.caption('Share within the selected geography and quarter. Only reported groups are shown.')
            ranks(summary,dim,key,20)
        export(summary.sort_values(key,ascending=False),'mix')
else:
    st.markdown("""#### Reading the numbers
**Value** is processed payment value in rupees. The extracts contain no revenue or active-user data.
Registered users are quarterly snapshots. Payments per user divides quarterly count by registered users and serves as an activity proxy.
Average payment divides total value by count. YoY compares the same quarter one year earlier. Shares compare each area with India.

**Units** · K = thousand, M = million, B = billion, T = trillion. Relief height runs from the quarterly minimum to maximum. Colour emphasizes smaller values. Negative growth bars are red and show the magnitude of decline.

**Coverage** · The six supplied PhonePe Pulse files cover 2018 Q1 to 2022 Q4. Brand coverage ends in 2022 Q1.
Four Arunachal Pradesh district rows have registrations only. Top lists are flags on district rows. They never add volume.
The map uses simplified [Vardhan Systems boundaries](https://github.com/Vardhan-Systems/vardhan-maps) © OpenStreetMap contributors, ODbL 1.0, for illustration.
""")
    table=st.selectbox('Full historical extract',['States','India','Districts','Payment types','Brands'])
    export(dict(zip(['States','India','Districts','Payment types','Brands'],[states,india,districts,categories,brands]))[table],table)


