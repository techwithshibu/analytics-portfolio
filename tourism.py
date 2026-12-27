from design import st,pd,px,plot,read,header,cards,table
import calendar
header('INDONESIA   /   2013–2022','Fieldnotes · Tourism analytics',
       'Explore 30 attractions, compare visitor groups and build a shortlist from past favourites.','#0c756a')
sites=read('sites')
modes=['Business','Couples','Family','Friends','Solo']
view=st.radio('Workspace',['Overview','Visitor mix','Trip planner','Model results'],horizontal=True,label_visibility='collapsed')
if view=='Overview':
    df=read('visits_summary').merge(sites.iloc[:,:3],on='Attraction')
    a,b,c=st.columns(3)
    area=a.selectbox('Destination',['All']+sorted(df.Area.unique()))
    group=b.selectbox('Travel group',['All']+modes)
    years=c.slider('Years',2013,2022,(2013,2022))
    df=df[df.VisitYear.between(*years)]
    if area!='All': df=df[df.Area==area]
    if group!='All': df=df[df.VisitMode==group]
    if df.empty:
        st.info('No visits recorded for this selection.')
        st.stop()
    cards(('Visits',f'{df.Visits.sum():,}'),('Mean rating',f'{df.Points.sum()/df.Visits.sum():.2f} / 5'),('Attractions',df.Attraction.nunique()))
    a,b=st.columns(2)
    with a:
        st.subheader('Recorded visits by year')
        plot(px.bar(df.groupby(['VisitYear','VisitMode']).Visits.sum().reset_index(),x='VisitYear',y='Visits',color='VisitMode',labels={'VisitYear':'Year'}))
    with b:
        st.subheader('Most visited attractions')
        top=df.groupby('Attraction')[['Visits','Points']].sum().sort_values('Visits',ascending=False)
        top['Rating']=(top.Points/top.Visits).round(2)
        plot(px.bar(top.head(8).iloc[::-1].reset_index(),x='Visits',y='Attraction',orientation='h',hover_data=['Rating'],labels={'Attraction':''}))
    st.caption('The dataset has sparse observations from 2020 onward. Counts describe coverage of this sample.')
    table(top.reset_index(),'attractions')
elif view=='Visitor mix':
    o=read('origins').set_index('Country')
    st.subheader('Travel groups across 15 leading origins')
    share=o.div(o.sum(axis=1),axis=0)
    plot(px.bar(share.iloc[::-1],orientation='h').update_xaxes(tickformat='.0%',title='Share of recorded visits'),510)
    table(o.reset_index(),'origins')
elif view=='Trip planner':
    s=read('scenarios')
    a,b,c=st.columns(3)
    country=a.selectbox('Home country',sorted(s.Country.unique()))
    month=b.selectbox('Travel month',range(1,13),format_func=lambda i:calendar.month_name[i])
    site=c.selectbox('Attraction to evaluate',sorted(s.Attraction.unique()))
    row=s[(s.Country==country)&(s.VisitMonth==month)&(s.Attraction==site)].iloc[0]
    likely=row[modes].astype(float).idxmax()
    group=a.selectbox('Preferred group',['Use prediction']+modes)
    mode=likely if group=='Use prediction' else group
    interest=b.selectbox('Interest',['Any']+sorted(sites.AttractionType.unique()))
    area=c.selectbox('Destination',['All']+sorted(sites.Area.unique()))
    liked=st.multiselect('Places you enjoyed',sorted(sites.Attraction))
    cards(('Predicted group',likely),('Model score',f'{row[likely]:.1%}'),('Estimated rating',f'{row["Rating_"+mode]:.2f} / 5'))
    st.caption('Precomputed random forest estimates for a new visitor. Group scores are uncalibrated. Favourites affect recommendations only.')
    score=.3*sites.Popularity+.45*sites[country]+.25*sites[mode]+.22*(sites.AttractionType==interest)
    if liked:
        sim=read('similarity')
        for name in liked:
            item=sites[sites.Attraction==name].iloc[0]
            score+=(.9*sim[name]+.05*(sites.AttractionType==item.AttractionType)+.04*(sites.Area==item.Area))/len(liked)
    show=sites[~sites.Attraction.isin(liked)].copy()
    if area!='All': show=show[show.Area==area]
    st.subheader('Suggested places')
    st.dataframe(show.assign(Score=score).nlargest(5,'Score')[['Attraction','Area','AttractionType','Score']].round(3),hide_index=True,width='stretch')
else:
    st.subheader('Held-out performance')
    st.write('Validation selected the weighted forest for travel group and the forest for rating. Compare macro F1 for group prediction and RMSE for ratings.')
    scores=read('metrics')
    for task in ['VisitMode','Rating']:
        st.dataframe(scores[(scores.Phase=='Test')&(scores.Task==task)].dropna(axis=1,how='all').drop(columns='Selected').round(4),hide_index=True,width='stretch')
    st.subheader('Returning visitors · recommendations')
    st.dataframe(read('ranking').round(4),hide_index=True,width='stretch')
    st.caption('Hit@5 measures whether at least one relevant place was suggested. The historical test used 859 returning travellers. The public planner uses selected favourites instead of visitor IDs.')
    with st.expander('Travel group performance'):
        st.dataframe(read('classes').rename(columns={'Unnamed: 0':'Group'}).round(3),hide_index=True)
st.caption('Source · Tourism experience project  /  Aggregated visit data  /  No traveller profiles published')
