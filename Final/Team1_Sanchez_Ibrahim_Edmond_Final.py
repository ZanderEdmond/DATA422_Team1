"""
DATA 422 Team 1 - Final project: Shiny for Python app
Team: Sanchez, Ibrahim, Edmond

How does weather sensitivity of flight delays and cancellations differ between a large hub
(Seattle-Tacoma, SEA) and smaller regional airports (Spokane GEG, Pasco PSC, Bellingham BLI)?

Run from the Final folder:   shiny run app.py
(app.py simply loads this file. The data used by the app is data/airport_days.csv, one row
per airport per day, built from the BTS flight records and NOAA hourly weather in Part 2.)
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from shiny import App, reactive, render, ui

# ----------------------------------------------------------------------------- data
DATA = Path(__file__).resolve().parent / "data" / "airport_days.csv"
df = pd.read_csv(DATA, parse_dates=["date"])
df["month"] = df["date"].dt.month
df["weekday"] = df["date"].dt.dayofweek
df["rainy_day"] = (df["precip_in"] > 0.05).astype(int)
df["windy_day"] = (df["peak_wind_mph"] >= 25).astype(int)
df["low_vis_day"] = (df["vis_lost_mi"] >= 6).astype(int)  # visibility fell below about 4 miles

AIRPORTS = ["SEA", "GEG", "PSC", "BLI"]
COLORS = {"SEA": "#1f77b4", "GEG": "#ff7f0e", "PSC": "#2ca02c", "BLI": "#d62728",
          "Hub (SEA)": "#1f77b4", "Regional": "#ff7f0e"}
OUTCOMES = {"delayed_pct": "Share of flights delayed 15+ min (%)",
            "cancelled_pct": "Share of flights cancelled (%)"}
WEATHER_VARS = {
    "precip_in": "Precipitation (inches)",
    "vis_lost_mi": "Visibility lost below 10 mi (miles)",
    "peak_wind_mph": "Peak wind or gust (mph)",
    "max_temp_f": "High temperature (F)",
    "min_temp_f": "Low temperature (F)",
    "snowfall_in": "Snowfall (inches)",
}
CONDITIONS = {
    "rainy_day": "Rain",
    "windy_day": "Windy",
    "low_vis_day": "Low visibility",
    "snow_day": "Snow",
    "thunderstorm": "Thunderstorm",
}
MODEL_TERMS = {
    "z_precip": "Precipitation (+1 SD)",
    "z_vis": "Lost visibility (+1 SD)",
    "z_wind": "Peak wind (+1 SD)",
    "snow_day": "Snow day",
    "thunderstorm": "Thunderstorm day",
}
MONTH_NAMES = {1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun", 7: "Jul"}
DATE_MIN, DATE_MAX = df["date"].min().date(), df["date"].max().date()
# Standardize over all 848 airport-days (same definition as the Part 2 report), so "+1 SD" means the same thing everywhere.
for _raw, _z in {"precip_in": "z_precip", "vis_lost_mi": "z_vis", "peak_wind_mph": "z_wind"}.items():
    df[_z] = (df[_raw] - df[_raw].mean()) / df[_raw].std()

plt.rcParams.update({"figure.dpi": 96, "font.size": 9, "axes.labelsize": 7, "axes.titlesize": 9, "xtick.labelsize": 8,
                     "ytick.labelsize": 8, "legend.fontsize": 8, "lines.linewidth": 1.4})


def subset(airports, d0, d1, drop_mar13, min_flights=0):
    out = df[df["airport"].isin(airports) & (df["date"] >= pd.Timestamp(d0))
             & (df["date"] <= pd.Timestamp(d1)) & (df["flights"] >= min_flights)]
    if drop_mar13:
        out = out[out["storm_day_mar13"] == 0]
    return out


def wavg(x, col):
    """Average rate weighted by flights, so busy days count more than quiet ones."""
    return np.average(x[col], weights=x["flights"]) if len(x) and x["flights"].sum() > 0 else np.nan


def note(ax, msg="No data for these filters"):
    ax.text(0.5, 0.5, msg, ha="center", va="center", transform=ax.transAxes, color="#666")
    ax.set_axis_off()


# ----------------------------------------------------------------------------- UI
overview = ui.nav_panel(
    "Overview",
    ui.layout_columns(
        ui.card(
            ui.card_header("Project question"),
            ui.markdown(
                "**How does weather sensitivity of flight delays and cancellations differ between a "
                "large hub and smaller regional airports?**\n\n"
                "We compare Seattle-Tacoma (**SEA**, the large hub) with Spokane (**GEG**), "
                "Pasco (**PSC**) and Bellingham (**BLI**), which we group as *regional*. "
                "The study period is **January 1 to July 31, 2026**."
            ),
        ),
        ui.card(
            ui.card_header("Data we used"),
            ui.markdown(
                "- **Flights:** U.S. Bureau of Transportation Statistics on-time records "
                "(213,466 flights nationwide; 110,170 depart from our four airports).\n"
                "- **Weather:** NOAA Local Climatological Data (hourly), one station per airport.\n"
                "- Each flight is matched to the weather at its departure airport on the same day. "
                "We then summarize each airport-day: share of flights delayed 15+ minutes, share "
                "cancelled, and that day's weather."
            ),
        ),
        col_widths=[6, 6],
    ),
    ui.output_ui("kpis"),
    ui.layout_columns(
        ui.card(
            ui.card_header("What we found"),
            ui.markdown(
                "1. **SEA's delays respond to severe weather** (thunderstorms add roughly 14 to 17 "
                "points to the daily delay rate) but only 3 SEA days had thunderstorms, so treat it as "
                "a strong hint.\n"
                "2. **Regional airports show a modest link to lost visibility.**\n"
                "3. **Cancellations are driven by one event:** the March 13 storm cancelled 40% of SEA's "
                "flights that day.\n"
                "4. **On an ordinary day, weather explains little** of the day-to-day variation once "
                "month and weekday are accounted for."
            ),
        ),
        ui.card(
            ui.card_header("How to use this app"),
            ui.markdown(
                "- **Visualizations:** pick airports, an outcome, a date range and a weather measure; "
                "the five charts update together.\n"
                "- **Tables:** browse the airport-day data (sortable and searchable) and a summary by "
                "airport.\n"
                "- **Model:** choose which weather conditions to include and see the regression "
                "estimates with 95% intervals.\n\n"
                "*Limits: one hub only, weather matched by day not by hour, and results show "
                "association, not cause.*"
            ),
        ),
        col_widths=[7, 5],
    ),
)

viz_sidebar = ui.sidebar(
    ui.input_checkbox_group("airports", "Airports", AIRPORTS, selected=AIRPORTS),
    ui.input_radio_buttons("outcome", "Outcome", {k: v for k, v in OUTCOMES.items()}, selected="delayed_pct"),
    ui.input_date_range("dates", "Date range", start=DATE_MIN, end=DATE_MAX, min=DATE_MIN, max=DATE_MAX),
    ui.input_select("wx", "Weather measure (scatter plot)", WEATHER_VARS, selected="precip_in"),
    ui.input_slider("minflights", "Minimum flights in an airport-day", 0, 50, 0, step=5),
    ui.input_switch("drop13", "Exclude March 13 storm", value=False),
    width=300,
)

viz = ui.nav_panel(
    "Visualizations",
    ui.layout_sidebar(
        viz_sidebar,
        ui.layout_columns(
            ui.card(ui.card_header("1. Over time (7-day average)"), ui.output_plot("plot_time", height="345px")),
            ui.card(ui.card_header("2. Rate by weather condition"), ui.output_plot("plot_cond", height="345px")),
            col_widths=[6, 6],
        ),
        ui.layout_columns(
            ui.card(ui.card_header("3. Outcome versus weather measure"), ui.output_plot("plot_scatter", height="345px")),
            ui.card(ui.card_header("4. Average by month"), ui.output_plot("plot_month", height="345px")),
            col_widths=[6, 6],
        ),
        ui.layout_columns(
            ui.card(ui.card_header("5. How the weather measures move together"), ui.output_plot("plot_corr", height="340px")),
            col_widths=[6],
        ),
    ),
)

tables = ui.nav_panel(
    "Tables",
    ui.layout_sidebar(
        ui.sidebar(
            ui.input_checkbox_group("t_airports", "Airports", AIRPORTS, selected=AIRPORTS),
            ui.input_select("t_group", "Group summary by", {"airport": "Airport", "group": "Hub vs regional",
                                                            "month": "Month"}, selected="airport"),
            ui.input_switch("t_drop13", "Exclude March 13 storm", value=False),
            width=280,
        ),
        ui.card(ui.card_header("Summary (rates weighted by number of flights)"), ui.output_data_frame("summary_tbl"), fill=False),
        ui.card(ui.card_header("Airport-day data (sort, filter and search)"), ui.output_data_frame("data_tbl")),
    ),
)

model = ui.nav_panel(
    "Model",
    ui.layout_sidebar(
        ui.sidebar(
            ui.input_select("m_outcome", "Outcome", OUTCOMES, selected="delayed_pct"),
            ui.input_radio_buttons("m_group", "Airports", {"Hub (SEA)": "Hub (SEA)", "Regional": "Regional (GEG, PSC, BLI)"},
                                   selected="Hub (SEA)"),
            ui.input_checkbox_group("m_terms", "Weather terms in the model", MODEL_TERMS,
                                    selected=list(MODEL_TERMS)),
            ui.input_switch("m_drop13", "Exclude March 13 (otherwise it gets its own control)", value=False),
            ui.markdown("*Every model also adjusts for month and day of week, and for the airport "
                        "when the regional group is chosen.*"),
            width=320,
        ),
        ui.output_ui("model_summary"),
        ui.layout_columns(
            ui.card(ui.card_header("Effect of each weather term, with 95% interval"), ui.output_plot("model_plot", height="360px")),
            ui.card(ui.card_header("Regression estimates"), ui.output_data_frame("model_tbl")),
            col_widths=[6, 6],
        ),
        ui.card(ui.card_header("How to read this"), ui.markdown(
            "Weighted least squares: each airport-day is weighted by its number of flights, and margins of error "
            "are clustered by date because flights on the same day share the same weather. A value is the change "
            "in the daily rate, in **percentage points**, for a one-standard-deviation increase (or for a "
            "yes/no day). If the interval crosses zero, we cannot tell the effect from no effect.")),
    ),
)

app_ui = ui.page_navbar(
    overview, viz, tables, model,
    title="DATA 422 Team 1: Weather and Flight Disruptions",
    id="tabs",
)


# ----------------------------------------------------------------------------- server
def server(input, output, session):

    @reactive.calc
    def d():
        r = input.dates()
        return subset(input.airports(), r[0], r[1], input.drop13(), input.minflights())

    # ---- overview
    @render.ui
    def kpis():
        n_f = int(df["flights"].sum())
        tiles = [
            (f"{n_f:,}", "flights at the four airports"),
            (f"{len(df):,}", "airport-days analyzed"),
            (f"{wavg(df, 'delayed_pct'):.1f}%", "of flights delayed 15+ min"),
            (f"{wavg(df, 'cancelled_pct'):.2f}%", "of flights cancelled"),
        ]
        return ui.layout_columns(*[ui.value_box(lbl, val) for val, lbl in tiles], col_widths=[3, 3, 3, 3])

    # ---- visualizations
    @render.plot
    def plot_time():
        data, y = d(), input.outcome()
        fig, ax = plt.subplots()
        if data.empty:
            note(ax); return fig
        for ap in AIRPORTS:
            s = data[data["airport"] == ap].sort_values("date")
            if s.empty:
                continue
            s = s.set_index("date")[y].rolling(7, min_periods=3).mean()
            ax.plot(s.index, s.values, label=ap, color=COLORS[ap], lw=1.6)
        ax.set_ylabel(OUTCOMES[y]); ax.legend(frameon=False, ncol=4, fontsize=8)
        fig.autofmt_xdate(); ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout(); return fig

    @render.plot
    def plot_cond():
        data, y = d(), input.outcome()
        fig, ax = plt.subplots()
        if data.empty:
            note(ax); return fig
        labels = ["Typical day"] + list(CONDITIONS.values())
        pos = np.arange(len(labels)); w = 0.38
        for i, grp in enumerate(["Hub (SEA)", "Regional"]):
            g = data[data["group"] == grp]
            if g.empty:
                continue
            vals = [wavg(g[(g[list(CONDITIONS)].sum(axis=1) == 0)], y)]
            vals += [wavg(g[g[c] == 1], y) for c in CONDITIONS]
            ax.bar(pos + (i - 0.5) * w, vals, w, label=grp, color=COLORS[grp])
        ax.set_xticks(pos); ax.set_xticklabels(labels, rotation=20, ha="right", fontsize=8)
        ax.set_ylabel(OUTCOMES[y]); ax.legend(frameon=False, fontsize=8)
        ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); return fig

    @render.plot
    def plot_scatter():
        data, y, x = d(), input.outcome(), input.wx()
        fig, ax = plt.subplots()
        if data.empty:
            note(ax); return fig
        for grp in ["Hub (SEA)", "Regional"]:
            g = data[data["group"] == grp]
            if len(g) < 3:
                continue
            ax.scatter(g[x], g[y], s=np.clip(g["flights"] / 6, 6, 70), alpha=0.35, color=COLORS[grp], label=grp)
            if g[x].nunique() > 1:
                b = np.polyfit(g[x], g[y], 1, w=np.sqrt(g["flights"]))
                xs = np.linspace(g[x].min(), g[x].max(), 50)
                ax.plot(xs, np.polyval(b, xs), color=COLORS[grp], lw=2)
        ax.set_xlabel(WEATHER_VARS[x]); ax.set_ylabel(OUTCOMES[y])
        ax.legend(frameon=False, fontsize=8, title="Dot size = flights")
        ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); return fig

    @render.plot
    def plot_month():
        data, y = d(), input.outcome()
        fig, ax = plt.subplots()
        if data.empty:
            note(ax); return fig
        months = sorted(data["month"].unique()); pos = np.arange(len(months)); w = 0.38
        for i, grp in enumerate(["Hub (SEA)", "Regional"]):
            g = data[data["group"] == grp]
            vals = [wavg(g[g["month"] == m], y) for m in months]
            ax.bar(pos + (i - 0.5) * w, vals, w, label=grp, color=COLORS[grp])
        ax.set_xticks(pos); ax.set_xticklabels([MONTH_NAMES[m] for m in months])
        ax.set_ylabel(OUTCOMES[y]); ax.legend(frameon=False, fontsize=8)
        ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); return fig

    @render.plot
    def plot_corr():
        data = d()
        fig, ax = plt.subplots()
        if len(data) < 5:
            note(ax); return fig
        cols = list(WEATHER_VARS)
        c = data[cols].corr()
        im = ax.imshow(c.values, cmap="RdBu_r", vmin=-1, vmax=1)
        short = ["Precip", "Lost vis.", "Wind", "High temp", "Low temp", "Snow"]
        ax.set_xticks(range(len(cols))); ax.set_xticklabels(short, rotation=30, ha="right", fontsize=8)
        ax.set_yticks(range(len(cols))); ax.set_yticklabels(short, fontsize=8)
        for i in range(len(cols)):
            for j in range(len(cols)):
                v = c.values[i, j]
                if np.isfinite(v):
                    ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=7,
                            color="white" if abs(v) > 0.6 else "black")
        fig.colorbar(im, ax=ax, fraction=0.046); fig.tight_layout(); return fig

    # ---- tables
    @reactive.calc
    def tdata():
        return subset(input.t_airports(), DATE_MIN, DATE_MAX, input.t_drop13())

    @render.data_frame
    def summary_tbl():
        data, by = tdata(), input.t_group()
        if data.empty:
            return render.DataTable(pd.DataFrame({"Message": ["No data for these filters"]}))
        rows = []
        for key, g in data.groupby(by):
            rows.append({
                ("Month" if by == "month" else "Airport" if by == "airport" else "Group"):
                    (MONTH_NAMES[key] if by == "month" else key),
                "Airport-days": len(g), "Flights": int(g["flights"].sum()),
                "Delayed 15+ min (%)": round(wavg(g, "delayed_pct"), 2),
                "Cancelled (%)": round(wavg(g, "cancelled_pct"), 2),
                "Avg precip (in)": round(g["precip_in"].mean(), 3),
                "Avg peak wind (mph)": round(g["peak_wind_mph"].mean(), 1),
                "Thunderstorm days": int(g["thunderstorm"].sum()),
            })
        return render.DataTable(pd.DataFrame(rows), summary=False, height="auto")

    @render.data_frame
    def data_tbl():
        out = tdata().drop(columns=["month", "weekday", "rainy_day", "windy_day", "low_vis_day"]).copy()
        out["date"] = out["date"].dt.strftime("%Y-%m-%d")
        return render.DataGrid(out, filters=True, summary=True, height="420px")

    # ---- model
    @reactive.calc
    def fitted():
        terms = list(input.m_terms())
        g = subset(AIRPORTS, DATE_MIN, DATE_MAX, input.m_drop13())
        g = g[g["group"] == input.m_group()].copy()
        y = input.m_outcome()
        if len(g) < 30 or not terms:
            return None
        use = [t for t in terms if g[t].nunique() > 1]
        if not use:
            return None
        rhs = " + ".join(use) + " + C(month) + C(weekday)"
        if not input.m_drop13():
            rhs += " + storm_day_mar13"
        if input.m_group() == "Regional":
            rhs += " + C(airport)"
        fit = smf.wls(f"{y} ~ {rhs}", g, weights=g["flights"]).fit(
            cov_type="cluster", cov_kwds={"groups": pd.factorize(g["date"])[0]})
        ci = fit.conf_int()
        rows = [{"Term": MODEL_TERMS[t], "Effect (pct. points)": round(fit.params[t], 2),
                 "95% low": round(ci.loc[t, 0], 2), "95% high": round(ci.loc[t, 1], 2),
                 "p-value": round(fit.pvalues[t], 3)} for t in use]
        skipped = [MODEL_TERMS[t] for t in terms if t not in use]
        return {"fit": fit, "tbl": pd.DataFrame(rows), "n": len(g), "flights": int(g["flights"].sum()),
                "skipped": skipped, "y": y}

    @render.ui
    def model_summary():
        m = fitted()
        if m is None:
            return ui.card(ui.markdown("**Pick at least one weather term.** (Terms with no variation in the chosen "
                                       "sample cannot be estimated.)"))
        t = m["tbl"]
        sig = t[(t["95% low"] > 0) | (t["95% high"] < 0)]
        if len(sig):
            parts = [f"{r['Term']} ({r['Effect (pct. points)']:+.1f} points)" for _, r in sig.iterrows()]
            msg = "Clear effects (interval excludes zero): " + "; ".join(parts) + "."
        else:
            msg = "No weather term has an interval that excludes zero, so none shows a clear effect here."
        extra = f" Not estimable here (no variation): {', '.join(m['skipped'])}." if m["skipped"] else ""
        return ui.card(ui.layout_columns(
            ui.value_box("Airport-days", f"{m['n']:,}"),
            ui.value_box("Flights", f"{m['flights']:,}"),
            ui.value_box("Weighted R-squared", f"{m['fit'].rsquared:.3f}"),
            col_widths=[3, 3, 3]),
            ui.markdown(f"**{OUTCOMES[m['y']]}.** {msg}{extra}"))

    @render.plot
    def model_plot():
        m = fitted()
        fig, ax = plt.subplots()
        if m is None:
            note(ax, "Choose at least one weather term"); return fig
        t = m["tbl"].iloc[::-1].reset_index(drop=True)
        col = COLORS[input.m_group()]
        ax.errorbar(t["Effect (pct. points)"], range(len(t)),
                    xerr=[t["Effect (pct. points)"] - t["95% low"], t["95% high"] - t["Effect (pct. points)"]],
                    fmt="o", color=col, capsize=4)
        ax.axvline(0, color="black", lw=1)
        ax.set_yticks(range(len(t))); ax.set_yticklabels(t["Term"])
        ax.set_xlabel("Change in the daily rate (percentage points)")
        ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); return fig

    @render.data_frame
    def model_tbl():
        m = fitted()
        if m is None:
            return render.DataTable(pd.DataFrame({"Message": ["Choose at least one weather term"]}))
        return render.DataTable(m["tbl"], summary=False)


app = App(app_ui, server)
