"""Load the six extracts at their native grain. No joins across independent dimensions."""
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).parent
KEY = ['State','Period']
DKEY = KEY + ['District']
BASE = ['Transactions','Value','Users']
METRICS = BASE + ['Average payment','Payments per user','Value per user',
                  'Transaction share','Value share','User share',
                  'Transactions YoY','Value YoY','Users YoY','Average payment YoY']
def read(name):
    df = pd.read_csv(ROOT/f'{name}.csv',index_col=0)
    if df.isna().any().any() or df.duplicated(list(df)[:4]).any():
        raise ValueError(f'Null or duplicate key in {name}')
    df['Period'] = df.year.astype(str)+' Q'+df.quarter.astype(str)
    df['State'] = df.states.str.replace('-',' ').str.title()
    if 'district' in df:
        df['District'] = df.district.str.removesuffix(' district').str.title()
        df.loc[(df.State=='Delhi') & (df.District=='Central'),'District']='Central Delhi'
        df=df.drop(columns='district')
    return df.drop(columns=['states','year','quarter']).rename(columns={
        'trans_counts':'Transactions','amount':'Value','registered_user_counts':'Users',
        'trans_type':'Category','brand':'Brand','user_counts':'Devices'})

def enrich(df, groups):
    df=df.sort_values(groups+['Period']).copy()
    df['Average payment']=df.Value/df.Transactions
    df['Payments per user']=df.Transactions/df.Users
    df['Value per user']=df.Value/df.Users
    for col,share in zip(BASE,METRICS[6:9]):
        df[share]=100*df[col]/df.groupby('Period')[col].transform('sum')
    prior=df[groups+['Period']+BASE+['Average payment']].copy()
    prior.Period=(prior.Period.str[:4].astype(int)+1).astype(str)+prior.Period.str[4:]
    prior=prior.rename(columns={c:c+' prior' for c in BASE+['Average payment']})
    df=df.merge(prior,on=groups+['Period'],how='left',validate='1:1')
    for col in BASE+['Average payment']:
        df[col+' YoY']=100*(df[col]/df.pop(col+' prior')-1)
    return df.replace([np.inf,-np.inf],np.nan)

def load():
    cat,brand,tx,us,top_t,top_u=[read(n) for n in
        ('aggregated_transaction','aggregated_user','map_transaction','map_user','top_transaction','top_user')]
    d=us.merge(tx,on=DKEY,how='outer',validate='1:1')
    for top,col in [(top_t,'Transactions'),(top_u,'Users')]:
        check=top.merge(d,on=DKEY,validate='1:1',suffixes=('','_map'))
        if len(check)!=len(top) or not check[col].eq(check[col+'_map']).all():
            raise ValueError('Top district mismatch')
        d=d.merge(top[DKEY].assign(**{'Top '+col:True}),on=DKEY,how='left',validate='1:1')
        d['Top '+col]=d['Top '+col].notna()
    state=d.groupby(KEY)[BASE].sum().reset_index()
    totals=cat.groupby(KEY)[BASE[:2]].sum()
    np.testing.assert_allclose(state[BASE[:2]],totals.reindex(state.set_index(KEY).index),rtol=0,atol=.05)
    devices=brand.groupby(KEY).Devices.sum()
    np.testing.assert_array_equal(devices,state.set_index(KEY).Users.reindex(devices.index))
    national=state.groupby('Period')[BASE].sum().reset_index()
    return enrich(state,['State']),enrich(national,[]),enrich(d,['State','District']),cat,brand


