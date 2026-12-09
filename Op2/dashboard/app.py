# Dash-sovellus: python -m dashboard.app -> http://127.0.0.1:8050

import plotly.graph_objects as go
from dash import Dash, Input, Output, State, dash_table, dcc, html

from dashboard import queries

# --- värit ---
SERIES_COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]
REGION_COLORS = {"europe": "#257de0", "americas": "#f47230", "asia": "#00b894"}
REGION_NAMES = {"europe": "Eurooppa", "americas": "Amerikat", "asia": "Aasia"}
TEXT = "#191919"
TEXT_MUTED = "#666666"
GRID = "#e6e6e6"
MAX_TEAMS = len(SERIES_COLORS)


def base_layout(title: str, **extra) -> dict:
    """Kaavioiden yhteinen ulkoasu"""
    return dict(
        title=dict(text=title, font=dict(size=16, color=TEXT), x=0, xanchor="left"),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(family="system-ui, sans-serif", color=TEXT_MUTED, size=12),
        margin=dict(l=60, r=20, t=50, b=40),
        hoverlabel=dict(bgcolor="white", font_color=TEXT),
        xaxis=dict(gridcolor=GRID, linecolor=GRID, zeroline=False),
        yaxis=dict(gridcolor=GRID, linecolor=GRID, zeroline=False),
        **extra,
    )


# --- data suodattimille ---
DATES = queries.snapshot_dates()
TOP_TEAMS = queries.latest_standings(region=None, limit=60)["team_name"].tolist()

app = Dash(__name__, title="CS2 VRS -dataputki")

card_style = {"background": "white", "borderRadius": "8px", "padding": "12px", "boxShadow": "0 1px 3px #0001"}

# --- layout ---
app.layout = html.Div(
    style={"fontFamily": "system-ui, sans-serif", "background": "#f6f6f6", "padding": "20px", "color": TEXT},
    children=[
        html.H1("CS2 – Valven VRS-ranking 2025–2026", style={"marginTop": 0}),
        html.P(
            f"Data: Valve Regional Standings (GitHub). Rankingeja {len(DATES)} kpl, "
            f"uusin {DATES[-1]}. Ottelut: uusimman rankingin 50 parasta joukkuetta, 6 kk.",
            style={"color": TEXT_MUTED},
        ),
        # suodattimet
        html.Div(
            style={**card_style, "display": "flex", "gap": "24px", "flexWrap": "wrap", "alignItems": "end"},
            children=[
                html.Div([
                    html.Label("Alue"),
                    dcc.Dropdown(
                        id="region",
                        options=[{"label": "Kaikki", "value": "all"}]
                        + [{"label": name, "value": key} for key, name in REGION_NAMES.items()],
                        value="all",
                        clearable=False,
                    ),
                ], style={"width": "180px"}),
                html.Div([
                    html.Label(f"Joukkueet kehityskaavioon (max {MAX_TEAMS})"),
                    dcc.Dropdown(id="teams", options=TOP_TEAMS, value=TOP_TEAMS[:4], multi=True),
                ], style={"flex": "1", "minWidth": "300px"}),
                html.Div([
                    html.Label("Aikaväli"),
                    dcc.RangeSlider(
                        id="date-range",
                        min=0,
                        max=len(DATES) - 1,
                        value=[0, len(DATES) - 1],
                        step=1,
                        allow_direct_input=False,
                        marks={i: DATES[i][:7] for i in range(0, len(DATES), 6)} | {len(DATES) - 1: DATES[-1][:7]},
                    ),
                ], style={"flex": "1", "minWidth": "300px"}),
                html.Div([
                    html.Label("Top-N pistekaavioon"),
                    dcc.Slider(id="top-n", min=5, max=30, step=5, value=15),
                ], style={"width": "220px"}),
            ],
        ),
        # muistaa joukkueiden värit
        dcc.Store(id="team-colors", data={}),
        html.Div(
            style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "16px", "marginTop": "16px"},
            children=[
                html.Div(dcc.Graph(id="rank-history"), style=card_style),
                html.Div(dcc.Graph(id="top-points"), style=card_style),
                html.Div(dcc.Graph(id="points-vs-form"), style=card_style),
                html.Div([
                    html.H3("Kuukauden suurimmat nousijat (top 100)", style={"fontSize": "16px", "marginTop": 0}),
                    dash_table.DataTable(id="movers", style_cell={"fontFamily": "system-ui", "padding": "6px", "textAlign": "left"},
                                         style_header={"fontWeight": "bold"}),
                ], style=card_style),
                html.Div([
                    html.H3("Joukkueen ottelut (6 kk)", style={"fontSize": "16px", "marginTop": 0}),
                    dcc.Dropdown(id="match-team", options=TOP_TEAMS[:50], value=TOP_TEAMS[0], clearable=False),
                    html.Div(id="match-summary", style={"margin": "8px 0", "color": TEXT_MUTED}),
                    dash_table.DataTable(id="match-table", page_size=10,
                                         style_cell={"fontFamily": "system-ui", "padding": "6px", "textAlign": "left"},
                                         style_header={"fontWeight": "bold"}),
                ], style={**card_style, "gridColumn": "1 / span 2"}),
            ],
        ),
    ],
)


def region_or_none(region: str) -> str | None:
    """all -> None"""
    return None if region == "all" else region


# --- callbackit ---


@app.callback(
    Output("rank-history", "figure"),
    Output("team-colors", "data"),
    Input("teams", "value"),
    Input("date-range", "value"),
    State("team-colors", "data"),
)
def update_rank_history(teams, date_range, team_colors):
    """Sijoituskaavio jossa joukkueen väri pysyy samana"""
    teams = (teams or [])[:MAX_TEAMS]
    team_colors = {team: color for team, color in team_colors.items() if team in teams}
    for team in teams:
        if team not in team_colors:
            free = [color for color in SERIES_COLORS if color not in team_colors.values()]
            team_colors[team] = free[0]

    start, end = DATES[date_range[0]], DATES[date_range[1]]
    history = queries.team_history(teams, start, end)

    figure = go.Figure()
    for team in teams:
        rows = history[history["team_name"] == team]
        figure.add_trace(go.Scatter(
            x=rows["snapshot_date"], y=rows["rank"], name=team, mode="lines+markers",
            line=dict(width=2, color=team_colors[team]), marker=dict(size=8),
            customdata=rows[["points", "roster"]],
            hovertemplate="<b>%{fullData.name}</b><br>%{x}<br>Sija %{y}<br>"
                          "Pisteet %{customdata[0]}<br>%{customdata[1]}<extra></extra>",
        ))
    figure.update_layout(**base_layout("Sijoituksen kehitys (1 = paras)", hovermode="closest",
                                       legend=dict(orientation="h", y=-0.15)))
    # sija 1 ylös
    worst_rank = history["rank"].max() if len(history) else 10
    figure.update_yaxes(range=[worst_rank + 1, 0.5], title="Sija")
    return figure, team_colors


@app.callback(Output("top-points", "figure"), Input("region", "value"), Input("top-n", "value"))
def update_top_points(region, top_n):
    """Top-N pistekaavio"""
    df = queries.latest_standings(region_or_none(region), top_n).iloc[::-1]  # paras ylös
    figure = go.Figure(go.Bar(
        x=df["points"], y=df["team_name"], orientation="h",
        marker=dict(color=SERIES_COLORS[0], cornerradius=4),
        customdata=df[["rank", "rank_change"]],
        hovertemplate="<b>%{y}</b><br>Sija %{customdata[0]}<br>Pisteet %{x}<br>"
                      "Muutos %{customdata[1]} sijaa<extra></extra>",
    ))
    figure.update_layout(**base_layout(f"VRS-pisteet, top {top_n}", bargap=0.25, height=450))
    figure.update_xaxes(title="Pisteet")
    return figure


@app.callback(Output("points-vs-form", "figure"), Input("region", "value"))
def update_points_vs_form(region):
    """Pisteet vs. voitto-%"""
    df = queries.points_vs_form(region_or_none(region))
    figure = go.Figure()
    for region_key, rows in df.groupby("region"):
        figure.add_trace(go.Scatter(
            x=rows["points"], y=rows["win_rate"] * 100, mode="markers",
            name=REGION_NAMES.get(region_key, region_key),
            marker=dict(size=10, color=REGION_COLORS.get(region_key, TEXT_MUTED), line=dict(width=2, color="white")),
            customdata=rows[["team_name", "rank", "matches_played", "form_last_5"]],
            hovertemplate="<b>%{customdata[0]}</b> (sija %{customdata[1]})<br>Pisteet %{x}<br>"
                          "Voitto-% %{y:.1f} (%{customdata[2]} ottelua)<br>"
                          "Viimeiset 5: %{customdata[3]}<extra></extra>",
        ))
    figure.update_layout(**base_layout("Pisteet vs. voittoprosentti (top 50)", height=450,
                                       legend=dict(orientation="h", y=-0.15)))
    figure.update_xaxes(title="VRS-pisteet")
    figure.update_yaxes(title="Voitto-%", ticksuffix=" %")
    return figure


@app.callback(Output("movers", "data"), Input("region", "value"))
def update_movers(region):
    """Nousijat-taulukko"""
    return queries.biggest_movers(region_or_none(region)).to_dict("records")


@app.callback(Output("match-table", "data"), Output("match-summary", "children"), Input("match-team", "value"))
def update_match_table(team):
    """Ottelutaulukko"""
    df = queries.team_matches(team)
    wins = (df["Tulos"] == "Voitto").sum()
    summary = f"{len(df)} ottelua: {wins} voittoa, {len(df) - wins} tappiota" if len(df) else "Ei otteluita"
    return df.to_dict("records"), summary


if __name__ == "__main__":
    app.run(debug=True)
