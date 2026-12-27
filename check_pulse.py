"""Run from the project directory with python verify.py."""
from streamlit.testing.v1 import AppTest
from model import load, METRICS
from pulse_charts import INDIA
s,n,d,c,b=load()
assert set(s.State)==set(INDIA) and len(s)==720 and len(n)==20
assert d.Transactions.isna().sum()==4 and len(d)==14640
assert n.iloc[-1].Transactions==12031197446 and n.iloc[-1].Users==433946553
assert abs(n.iloc[-1].Value-18914888517976.98)<.1
assert b.Period.max()=='2022 Q1'
assert s['Users YoY'].isna().sum()==144
app=AppTest.from_file('phonepe.py',default_timeout=20).run()
assert not app.exception
app.selectbox[1].select('Delhi')
app.selectbox[3].select('2D map')
for m in METRICS:
    app.selectbox[2].select(m).run()
    assert not app.exception,m
app.selectbox[0].select('2018 Q1').run()
assert app.info
for page in ['Districts','Payments','Devices','Data & methods']:
    app.segmented_control[0].set_value(page).run()
    assert not app.exception,page
    if page=='Districts':
        app.selectbox[4].select('Top Users').run()
        assert not app.exception
app.selectbox[0].select('2022 Q4')
app.segmented_control[0].set_value('Devices').run()
assert app.info and not app.exception
print('Reconciliation, 13 metrics, five views and coverage checks passed.')


