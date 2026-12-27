from streamlit.testing.v1 import AppTest
for file in ['football','funds','tourism','phonepe','portfolio']:
 app=AppTest.from_file(file+'.py',default_timeout=30).run()
 assert not app.exception, file
 print(file,[x.message for x in app.exception], [m.value for m in app.metric])
 if app.radio:
  for v in app.radio[0].options[1:]:
   app.radio[0].set_value(v).run()
   assert not app.exception,v
   print(v,[x.message for x in app.exception])

import pandas as pd
import numpy as np
s=pd.read_csv('sim_results.csv')
checkpoints=s.groupby(['league_shortcut','season_start_year','as_of_matchday'])
assert len(checkpoints)==700 and checkpoints.size().eq(18).all()
assert np.allclose(checkpoints.p_title.sum(),1)
assert np.allclose(checkpoints.p_top4.sum(),4)
assert np.allclose(checkpoints.p_relegation.sum(),3)
assert len(pd.read_csv('fixtures.csv'))==6120
v=pd.read_csv('validation.csv')
assert len(v)==360 and (v.official_rank==v.computed_rank).all() and v.points_diff.eq(0).all()
f=pd.read_csv('funds.csv')
assert np.allclose(f.score,.5*f.returns_3yr_n+.2*(1-f.expense_ratio_n)+.15*f.age_score+.15*f.consistent)
assert pd.read_csv('visits_summary.csv').Visits.sum()==49208
sc=pd.read_csv('scenarios.csv')
assert len(sc)==5400 and np.allclose(sc.iloc[:,3:8].sum(axis=1),1)
print('Data checks passed.')
