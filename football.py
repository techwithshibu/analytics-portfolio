from design import st,pd,px,plot,read,header,cards,table
from elo import EloParameters,poisson_goal_means,three_way_probabilities
import numpy as np

def standings(matches,teams,day):
    games=matches[matches.matchday<=day]
    records=[]
    for side,opp in [('home','away'),('away','home')]:
        g=games[side+'_goals_ft']
        a=games[opp+'_goals_ft']
        records.append(pd.DataFrame(dict(Club=games[side+'_team_id'],P=1,W=g>a,D=g==a,L=g<a,GF=g,GA=a,GD=g-a,Pts=3*(g>a)+(g==a))))
    out=pd.concat(records).groupby('Club').sum().reindex(teams,fill_value=0)
    return out.sort_values(['Pts','GD','GF'],ascending=False).reset_index()

header('GERMANY   /   2016–17 TO 2025–26','Bundesliga match intelligence',
       'Replay a matchday, compare team strength and explore 10,000 simulated season finishes.','#006a65')
clubs=read('clubs').set_index('team_id').team_name
a,b,c=st.columns(3)
league=a.selectbox('Division',['bl1','bl2'],format_func=lambda x:'Bundesliga' if x=='bl1' else '2. Bundesliga')
year=b.selectbox('Season',range(2025,2015,-1),index=3,format_func=lambda n:f'{n}/{(n+1)%100:02}')
day=c.slider('Matchday completed',0,34,24)
def season(name):
    t=read(name)
    return t[(t.league_shortcut==league)&(t.season_start_year==year)]
games=season('fixtures')
teams=sorted(games.home_team_id.unique(),key=clubs.get)
stand=standings(games,teams,day)
stand.Club=stand.Club.map(clubs)
stand.insert(0,'#',np.arange(1,19) if day else ['–']*18)
race=season('sim_results')
race['Club']=race.team_id.map(clubs)
now=race[race.as_of_matchday==day].sort_values('p_title',ascending=False)
cards(('Fixtures played',int(stand.P.sum()/2)),('Goals',int(stand.GF.sum())),('Leading points',stand.Pts.max()),('Highest title chance',f'{now.p_title.max():.1%}'))
view=st.radio('Explore',['Standings','Team profile','Match predictor','Title race','Home advantage','Model checks'],horizontal=True,label_visibility='collapsed')
ratings=season('elo_checkpoint')
ratings['Club']=ratings.team_id.map(clubs)
if view=='Standings':
    left,right=st.columns([1.4,1])
    with left:
        st.subheader('League table')
        table(stand,'standings')
    with right:
        st.subheader('Title chances')
        plot(px.bar(now.head(7).iloc[::-1],x='p_title',y='Club',orientation='h',text_auto='.1%',labels={'p_title':'Probability','Club':''}).update_xaxes(tickformat='.0%'),375)
    st.caption('Table uses scheduled rounds and orders by points, goal difference and goals scored. Forecasts use actual kickoff cutoffs. Postponements can create differences.')
elif view=='Team profile':
    club=st.selectbox('Club',teams,format_func=clubs.get)
    h=read('elo_checkpoint')
    h=h[(h.team_id==club)&(h.league_shortcut==league)].sort_values(['season_start_year','as_of_matchday'])
    st.subheader('Elo strength across seasons in this division')
    plot(px.line(h,x='cutoff_utc',y='rating',labels={'rating':'Elo','cutoff_utc':'Checkpoint'}))
    t=games[((games.home_team_id==club)|(games.away_team_id==club))&(games.matchday<=day)].sort_values('matchday',ascending=False)
    table(pd.DataFrame({'Round':t.matchday,'Home':t.home_team_id.map(clubs),'HG':t.home_goals_ft,'AG':t.away_goals_ft,'Away':t.away_team_id.map(clubs)}),'fixtures')
elif view=='Match predictor':
    a,b=st.columns(2)
    home=a.selectbox('Home',teams,format_func=clubs.get)
    away=b.selectbox('Away',[t for t in teams if t!=home],format_func=clubs.get)
    p=read('model_parameters').set_index('league_shortcut').loc[league]
    pars=EloParameters(p.k_factor,p.home_advantage,p.home_goal_mean,p.away_goal_mean,(0.,0.,0.))
    r=ratings[ratings.as_of_matchday==day].set_index('team_id').rating
    hg,ag=poisson_goal_means(r[home],r[away],pars)
    probs=three_way_probabilities(hg,ag)
    st.subheader(f'{clubs[home]} vs {clubs[away]}')
    cards(*[(k,f'{v:.1%}') for k,v in zip(['Home win','Draw','Away win'],probs)])
    st.write(f'Expected goals · {hg:.2f} home / {ag:.2f} away. Hypothetical match using the selected checkpoint.')
elif view=='Title race':
    picks=st.multiselect('Compare clubs',sorted(now.Club),default=now.Club.head(4).tolist())
    key=st.selectbox('Finish',['p_title','p_top4','p_relegation'],format_func=lambda s:dict(p_title='Champions',p_top4='Top four',p_relegation='Bottom three')[s])
    if picks: plot(px.line(race[race.Club.isin(picks)],x='as_of_matchday',y=key,color='Club',labels={'as_of_matchday':'Matchday',key:'Probability'}).update_yaxes(tickformat='.0%'))
    table(now[['Club','expected_points','p_title','p_top4','p_relegation']].round(4),'simulation')
    st.caption('Bottom three includes the playoff place. Probabilities are fractions from 0 to 1. Simulations hold checkpoint ratings fixed.')
elif view=='Home advantage':
    m=read('fixtures').query('league_shortcut==@league').copy()
    m['Home win']=m.home_goals_ft>m.away_goals_ft
    rates=m.groupby('season_start_year')['Home win'].mean().reset_index()
    plot(px.bar(rates,x='season_start_year',y='Home win',text_auto='.1%',labels={'season_start_year':'Season starting year'}).update_yaxes(tickformat='.0%'))
    st.write(f'Attendance recorded for {m.attendance.notna().mean():.1%} of fixtures in this division. A change in home wins during 2020/21 cannot establish a crowd effect.')
else:
    val=read('validation')
    ok=(val.official_points==val.computed_points)&(val.official_rank==val.computed_rank)
    st.write(f'{ok.sum()} / {len(val)} official points and positions matched across both divisions. Training seasons 2016/17–2018/19. Test seasons 2019/20–2025/26. Lower Brier score and log loss indicate better predictions.')
    table(read('model_scorecard').round(4),'evaluation')
    cal=read('model_calibration').query('league_shortcut==@league and model_name=="elo"')
    plot(px.scatter(cal,x='mean_probability',y='actual_frequency',size='n_matches',color='outcome').add_shape(type='line',x0=0,y0=0,x1=1,y1=1,line_dash='dot'))
st.caption('Source · OpenLigaDB  /  Historical replay  /  First three seasons are in-sample.')

