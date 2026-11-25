from pathlib import Path
import os
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from dash import Dash, dcc, html, Input, Output, ctx
from flask import send_from_directory
from find_your_sound import layout, register_callbacks

ROOT = Path(__file__).resolve().parent
app = Dash(__name__, title='Spotify Music Intelligence')
server = app.server
@server.route('/dashboard/<name>')
def dashboard(name):
    if name not in ('genre_explorer_dashboard.html','what_makes_a_hit_dashboard.html'):
        return 'Not found', 404
    return send_from_directory(ROOT, name)

def frame(name):
    return html.Iframe(src='/dashboard/'+name, style={'width':'100%','height':'max(760px, calc(100vh - 105px))','border':'0','display':'block'}, title=name)

app.layout = html.Div([
    html.Header([html.Span('♫', className='brand-icon'), html.Div([html.H1('Spotify Music Intelligence'), html.Small('Explore · Analyze · Discover')])]),
    dcc.Tabs(id='navigation', value='genre', children=[dcc.Tab(label='1. Genre Explorer',value='genre',className='nav-tab',selected_className='nav-selected'),dcc.Tab(label='2. What Makes a Hit?',value='hits',className='nav-tab',selected_className='nav-selected'),dcc.Tab(label='3. Find Your Sound',value='sound',className='nav-tab',selected_className='nav-selected')]),
    html.Div(frame('genre_explorer_dashboard.html'),id='genre-panel'),
    html.Div(frame('what_makes_a_hit_dashboard.html'),id='hits-panel',style={'display':'none'}),
    html.Div(layout(),id='sound-panel',style={'display':'none'})
])
@app.callback(Output('genre-panel','style'),Output('hits-panel','style'),Output('sound-panel','style'),Input('navigation','value'))
def navigate(tab):
    return tuple({'display':'block' if tab==key else 'none'} for key in ('genre','hits','sound'))
register_callbacks(app)
if __name__ == '__main__':
    app.run(host='0.0.0.0',port=int(os.environ.get('PORT',8050)),debug=False)
