"""Build public summaries from the local, restricted visits table."""
import sys
from tour_engine import MODES, Ranker, candidates, attach, pd, np

if __name__ == '__main__':
    d=pd.read_csv(sys.argv[1])
    r=Ranker(d)
    sites=r.items[['Attraction','Area','AttractionType']].copy()
    sites['Popularity']=r.pop
    countries=d.Country.value_counts().head(15).index
    for name in [*countries,*MODES]:
        sites[name]=r.segment['VisitMode' if name in MODES else 'Country'][name]
    sites.to_csv('sites.csv',index=False)
    pd.DataFrame(r.sim,columns=sites.Attraction).to_csv('similarity.csv',index=False)
    d.groupby(['VisitYear','VisitMode','Attraction']).Rating.agg(Visits='size',Points='sum').reset_index().to_csv('visits_summary.csv',index=False)
    d.groupby(['Country','VisitMode']).size().unstack(fill_value=0).loc[countries].to_csv('origins.csv')
    x=attach(d)
    grid=sites.iloc[:,:3].merge(d[d.Country.isin(countries)].groupby('Country')[['Region','Continent']].agg(lambda s:s.mode()[0]).reset_index(),how='cross').merge(pd.DataFrame({'VisitMonth':range(1,13)}),how='cross')
    row=attach(grid.assign(UserId=-1),d.iloc[:0])
    clf=candidates('VisitMode')['Weighted forest'].fit(x,d.VisitMode)
    reg=candidates('Rating')['Forest'].fit(x,d.Rating)
    out=grid[['Attraction','Country','VisitMonth']].copy()
    out[clf.classes_]=clf.predict_proba(row)
    for mode in MODES:
        out['Rating_'+mode]=reg.predict(row.assign(VisitMode=mode))
    out.to_csv('scenarios.csv',index=False,float_format='%.6f')
