import json
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.colors import sample_colorscale
from model import ROOT

INDIA=json.loads((ROOT/'india.json').read_text())
SCALE=['#dcd5ff','#ad95ff','#8052ed','#5723be','#301075']

def fmt(x,metric):
    if pd.isna(x): return '—'
    if 'YoY' in metric or 'share' in metric: return f'{x:,.2f}%'
    if metric=='Payments per user': return f'{x:,.2f}'
    prefix='₹' if metric in ['Value','Value per user','Average payment'] else ''
    for div,unit in [(1e12,'T'),(1e9,'B'),(1e6,'M'),(1e3,'K')]:
        if x>=div and metric not in ['Average payment','Value per user']:
            return f'{prefix}{x/div:.2f}{unit}'
    return prefix+format(x,',.2f' if prefix else ',.0f')

def atlas(frame,metric,focus,flat):
    values=frame.set_index('State')[metric]
    low,high=values.min(),values.max()
    fig=go.Figure()
    for name,parts in INDIA.items():
        value=values[name]
        t=(value-low)/(high-low) if high>low else .5
        color=sample_colorscale(SCALE,[float(t**.65)])[0]
        if name==focus: color='#00a797'
        h=.12+5*t
        points,faces=[],[]
        bx,by=[],[]
        for xy,tri,rings in parts:
            offset=len(points)
            n=len(xy)
            points.extend([[x,y,h] for x,y in xy]+[[x,y,0] for x,y in xy])
            faces.extend((np.array(tri)+offset).tolist())
            start=0
            for size in rings:
                for a in range(start,start+size):
                    b=start+(a-start+1)%size
                    i,j=a+offset,b+offset
                    faces.extend([[i,j,i+n],[j,j+n,i+n]])
                    bx.append(xy[a][0]); by.append(xy[a][1])
                bx.extend([xy[start][0],None]); by.extend([xy[start][1],None])
                start+=size
        label=f'<b>{name}</b><br>{metric} · {fmt(value,metric)}<extra></extra>'
        if flat:
            fig.add_scatter(x=bx,y=by,fill='toself',mode='lines',line=dict(width=.8,color='white'),
                            fillcolor=color,hoveron='fills',name=name+' · '+fmt(value,metric),hovertemplate=label)
        else:
            x,y,z=zip(*points)
            i,j,k=zip(*faces)
            fig.add_mesh3d(x=x,y=y,z=z,i=i,j=j,k=k,color=color,name=name,hovertemplate=label,
                           flatshading=True,lighting=dict(ambient=.80,diffuse=.49,specular=.05))
    axis=dict(visible=False)
    fig.update_layout(height=435,margin=dict(l=0,r=0,t=0,b=0),showlegend=False,
        paper_bgcolor='white',plot_bgcolor='white',xaxis=axis,yaxis=dict(visible=False,scaleanchor='x'),
        scene=dict(xaxis=axis,yaxis=axis,zaxis=axis,aspectmode='manual',
                   aspectratio=dict(x=1.86,y=2.02,z=.32),camera=dict(eye=dict(x=.12,y=-.75,z=1.29),
                   projection=dict(type='orthographic'))))
    return fig

def trend(df,metric,period):
    y=df[metric]
    fig=go.Figure(go.Scatter(x=df.Period,y=y,mode='lines+markers',line=dict(color='#6434dc',width=3),
        marker=dict(size=[11 if p==period else 5 for p in df.Period]),
        fill='tozeroy',fillcolor='rgba(104,69,216,.09)',text=[fmt(v,metric) for v in y],
        hovertemplate='%{x} · %{text}<extra></extra>'))
    fig.update_layout(height=250,margin=dict(t=10,l=5,r=10,b=10),plot_bgcolor='white',
        xaxis=dict(tickvals=list(df.Period[::4])+[df.Period.iloc[-1]],showgrid=False),
        yaxis=dict(gridcolor='#eeeaf7',rangemode='tozero',tickprefix='₹' if metric in ['Value','Value per user','Average payment'] else '',
                   ticksuffix='%' if 'share' in metric or 'YoY' in metric else ''))
    return fig

