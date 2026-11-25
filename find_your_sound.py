from pathlib import Path
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from dash import dcc, html, Input, Output, ctx

DF = pd.read_csv(Path(__file__).resolve().parent/'spotify_cleaned.csv').dropna(subset=['track_name','artists','danceability','energy','valence','track_id'])
GREEN='#1DB954'
FEATURES=['energy','danceability','valence']

def layout():
    return html.Div([html.H2('Find Your Sound'),html.P('Move the sliders to set your vibe, then explore your matches.'),html.H3('Set Your Vibe'),html.Div([html.Div([html.Label(label),dcc.Slider(1,10,1,value=5,id='sound-'+key,marks={i:str(i) for i in range(1,11)})]) for key,label in zip(FEATURES,['Energy','Danceability','Valence (Mood)'])],className='sliders'),html.Label('Recommended Artists'),dcc.Dropdown(id='sound-artist',clearable=False),html.Div([html.Section([html.H3('Top Matching Songs'),html.P('Click a bar or select a track below.'),dcc.Graph(id='sound-bar'),html.Label('Select a track'),dcc.Dropdown(id='sound-song',clearable=False)]),html.Section([html.H3(id='sound-title'),html.P(id='sound-meta'),dcc.Graph(id='sound-radar'),html.Iframe(id='sound-player',title='Spotify player',style={'width':'100%','height':'152px','border':'0','borderRadius':'12px'},allow='autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture')])],className='sound-grid')],className='sound-page')

def scored(e,d,v):
    score=(1-np.sqrt(((DF[FEATURES]-[e/10,d/10,v/10])**2).sum(axis=1))/np.sqrt(3))*100
    return DF.assign(match_score=score.round(1)).sort_values(['match_score','popularity'],ascending=False).drop_duplicates('track_id')

def register_callbacks(app):
    sliders=[Input('sound-'+k,'value') for k in FEATURES]
    @app.callback(Output('sound-artist','options'),Output('sound-artist','value'),*sliders)
    def artists(e,d,v):
        names=scored(e,d,v).head(25).artists.value_counts().index.tolist()[:15]
        return ['All']+names,'All'
    @app.callback(Output('sound-bar','figure'),Output('sound-song','options'),Output('sound-song','value'),Input('sound-artist','value'),*sliders)
    def matches(artist,e,d,v):
        data=scored(e,d,v)
        if artist and artist!='All': data=data[data.artists==artist]
        data=data.head(5)
        rev=data.iloc[::-1]
        fig=go.Figure(go.Bar(x=rev.match_score,y=[f'{n[:32]} — {i+1}' for i,n in enumerate(rev.track_name)],customdata=rev.track_id,orientation='h',marker_color=GREEN,text=[f'{x}%' for x in rev.match_score],textposition='outside',hovertemplate='%{x}% match<extra></extra>'))
        fig.update_layout(template='plotly_dark',paper_bgcolor='#181818',plot_bgcolor='#181818',height=300,margin=dict(l=10,r=40,t=10,b=40),xaxis=dict(title='Match %',range=[0,108]),clickmode='event')
        opts=[{'label':f'{r.track_name} — {r.artists}','value':r.track_id} for r in data.itertuples()]
        return fig,opts,opts[0]['value'] if opts else None
    @app.callback(Output('sound-title','children'),Output('sound-meta','children'),Output('sound-radar','figure'),Output('sound-player','src'),Input('sound-song','value'),Input('sound-bar','clickData'),*sliders)
    def detail(track,click,e,d,v):
        if ctx.triggered_id=='sound-bar' and click: track=click['points'][0]['customdata']
        rows=DF[DF.track_id==track]
        if rows.empty: return 'Select a song','',go.Figure(),''
        s=rows.iloc[0]; cats=['Energy','Danceability','Valence','Acousticness','Liveness']; user=[e/10,d/10,v/10,.5,.5]; song=[s[k] for k in FEATURES+['acousticness','liveness']]
        fig=go.Figure()
        for vals,name,color in [(user,'Your settings (other features fixed at 0.5)',GREEN),(song,'Song profile','#ff6b6b')]:
            fig.add_trace(go.Scatterpolar(r=vals+[vals[0]],theta=cats+[cats[0]],fill='toself',name=name,line=dict(color=color)))
        fig.update_layout(template='plotly_dark',paper_bgcolor='#181818',polar=dict(radialaxis=dict(range=[0,1])),height=310,margin=dict(l=55,r=55,t=25,b=40),legend=dict(orientation='h',y=-.15))
        return s.track_name,f'{s.artists} · {s.track_genre} · Popularity {s.popularity}',fig,f'https://open.spotify.com/embed/track/{track}?theme=0'
