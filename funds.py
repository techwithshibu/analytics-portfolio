from design import st,read,plot,header,table,cards,px,pd
header('INDIAN MUTUAL FUNDS   /   HISTORICAL SNAPSHOT','Fund explorer',
       'Compare costs, historical returns and risk across 793 scheme records.','#394a9a')
df=read('funds')
a,b,c=st.columns(3)
cat=a.selectbox('Category',['All']+sorted(df.category.unique()))
if cat!='All': df=df[df.category==cat]
sub=b.multiselect('Subcategory',sorted(df.sub_category.unique()))
if sub: df=df[df.sub_category.isin(sub)]
risk=c.slider('Maximum risk level',1,6,6)
a,b,c=st.columns(3)
fee=a.slider('Maximum expense ratio (%)',0.,2.60,2.60,.05)
amc=b.multiselect('Fund house',sorted(df.amc_name.unique()))
penalty=c.slider('Risk weight (%)',0,50,0,5)
df=df[(df.expense_ratio<=fee)&(df.risk_level<=risk)].copy()
if amc: df=df[df.amc_name.isin(amc)]
if df.empty:
    st.info('No records meet these filters. Increase the fee or risk limit.')
    st.stop()
df['Score']=100*((1-penalty/100)*df.score+penalty/100*(6-df.risk_level)/5)
df=df.sort_values(['Score','rank'],ascending=[False,True]).reset_index(drop=True)
df['Record']=df.scheme_name+' · #'+df['rank'].astype(str)
cards(('Matching records',len(df)),('Median 3Y return',f'{df.returns_3yr.median():.2f}%'),
      ('Median expense',f'{df.expense_ratio.median():.2f}%'),('Highest score',f'{df.Score.max():.1f} / 100'))
overview,compare,methods=st.tabs(['Risk & return','Compare records','Scoring method'])
with overview:
    x,y=st.columns([1.4,1])
    with x:
        st.subheader('Returns versus costs')
        plot(px.scatter(df,x='expense_ratio',y='returns_3yr',color='category',hover_name='Record',
              hover_data=['risk_level','Score'],opacity=.72,labels={'expense_ratio':'Expense ratio (%)','returns_3yr':'3Y return (%)'}))
    with y:
        st.subheader('Median return by risk level')
        med=df.groupby('risk_level').returns_3yr.median().reset_index()
        plot(px.bar(med,x='risk_level',y='returns_3yr',text_auto='.1f',labels={'risk_level':'Risk level','returns_3yr':'3Y return (%)'}))
    st.subheader('Top 30 within selection')
    table(df[['Record','category','risk_level','returns_1yr','returns_3yr','expense_ratio','fund_age_yr','Score']].head(30).round(3),'shortlist')
with compare:
    picks=st.multiselect('Choose up to five records',df.Record,default=df.Record.head(3).tolist(),max_selections=5)
    comp=df[df.Record.isin(picks)].set_index('Record')
    if picks:
        st.dataframe(comp[['amc_name','sub_category','min_sip','min_lumpsum','fund_size_cr','expense_ratio','risk_level','sd','sharpe','returns_1yr','returns_3yr','Score']].T.astype(str),width='stretch')
    else: st.info('Select records to compare.')
with methods:
    st.markdown("""The original notebook weights 3-year return at 50%, low expenses at 20%, age at 15% and positive 1-year return at 15%. Return and expenses use full-sample min–max scaling. Age scores peak from 5 to 8 years. A positive year is a weak indicator of consistency.

The risk slider blends the original score with (6 − risk level) / 5. Filters do not rescale individual scores. The record number is the original rank and distinguishes repeated names. Zero expenses are retained as supplied and may represent missing fees.""")
st.caption('Undated educational dataset · Past returns do not predict future results. Scores are descriptive and do not constitute investment advice.')
