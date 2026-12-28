# pyright: reportUnknownMemberType=false, reportUnusedImport=false, reportMissingImports=false
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal

if TYPE_CHECKING:
    import pandas as pd
    from altair import Chart as AltairChart
    from bokeh.model import Model as BokehModel
    from holoviews.core import Dimensioned as HoloviewsDimensioned
    from matplotlib.figure import Figure as MatplotlibFigure
    from narwhals.typing import IntoFrame
    from plotly.graph_objects import Figure as PlotlyFigure

    from pfund_plot.plots.lazy import LazyPlot

import datetime
from pathlib import Path

import narwhals as nw

DataTool = Literal["pandas", "polars", "dask"]


def load_js(path: str) -> str:
    js_code = Path(path).read_text()
    return f"<script>{js_code}</script>"


def convert_to_datetime(
    date: str | datetime.date | pd.Timestamp,
) -> datetime.datetime:
    """Convert various date types to a naive UTC datetime.

    Always returns tz-naive datetime (in UTC) because Panel/Bokeh widgets
    don't handle tz-aware datetimes consistently in their internal validation.
    """
    if isinstance(date, str):
        dt = datetime.datetime.fromisoformat(date)
    elif isinstance(date, datetime.datetime):
        dt = date
    elif isinstance(date, datetime.date):
        dt = datetime.datetime(date.year, date.month, date.day)
    elif isinstance(date, pd.Timestamp):
        dt = date.to_pydatetime()
    else:
        raise ValueError(f"Invalid date type: {type(date)}")
    # convert to UTC then strip tzinfo — Panel widgets don't handle tz-aware datetimes consistently
    if dt.tzinfo is not None:
        dt = dt.astimezone(datetime.UTC).replace(tzinfo=None)
    return dt


def is_daily_data(df: nw.DataFrame[Any]) -> bool:
    """Checks if the 'resolution' column is '1d' and the "ts" column by comparing the first two rows to see if the data is daily data."""
    if df.is_empty():
        return False
    if "resolution" in df.columns and df.select("resolution").row(0)[0] == "1d":
        return True
    assert "date" in df.columns, "DataFrame must have a 'date' column"
    assert isinstance(df.select("date").row(0)[0], datetime.datetime), (
        '"date" column must be of type datetime'
    )
    date1 = df.select("date").row(0)[0]
    if df.shape[0] >= 2:
        date2 = df.select("date").row(1)[0]
        delta = date2 - date1
        return delta == datetime.timedelta(days=1)
    return False


def load_panel_extensions(extensions: list[str] | None = None):
    import panel as pn

    extensions = extensions or []
    for extension in extensions:
        if extension not in pn.extension._loaded_extensions:
            pn.extension(extension)
            print(f"loaded Panel extension: {extension}")


def match_df_with_data_tool(df: IntoFrame) -> DataTool:
    import pandas as pd

    try:
        import polars as pl
    except ImportError:
        pl = None
    try:
        import dask.dataframe as dd
    except ImportError:
        dd = None

    if isinstance(df, pd.DataFrame):
        return "pandas"
    elif pl and isinstance(df, (pl.DataFrame, pl.LazyFrame)):
        return "polars"
    elif dd and isinstance(df, dd.DataFrame):
        return "dask"
    else:
        raise ValueError(
            f"Unsupported dataframe type: {type(df)!r}. "
            + "Expected a pandas.DataFrame, polars.DataFrame/LazyFrame, or dask.dataframe.DataFrame."
        )


def import_hvplot_df_module(data_tool: DataTool | str) -> None:

    data_tool = data_tool.lower()
    if data_tool == "pandas":
        import hvplot.pandas
    elif data_tool == "polars":
        import hvplot.polars
    elif data_tool == "dask":
        import hvplot.dask  # noqa: F401
    else:
        raise ValueError(
            f"Unsupported data tool: {data_tool}, must be one of ['pandas', 'polars', 'dask']"
        )


def convert_to_lazy_plot(
    obj: PlotlyFigure
    | AltairChart
    | MatplotlibFigure
    | BokehModel
    | HoloviewsDimensioned,
) -> LazyPlot:
    """Convert plotting library figures to LazyPlot instances."""
    import pfund_plot as plt

    # Plotly
    try:
        import plotly.graph_objects as go

        if isinstance(obj, go.Figure):
            return plt.plotly(obj)
    except ImportError:
        pass

    # Altair (TopLevelMixin is the common base for Chart, LayerChart, HConcatChart, VConcatChart, ConcatChart, FacetChart, RepeatChart)
    try:
        from altair import TopLevelMixin

        if isinstance(obj, TopLevelMixin):
            return plt.altair(obj)
    except ImportError:
        pass

    # Matplotlib
    try:
        from matplotlib.figure import Figure as MatplotlibFigure

        if isinstance(obj, MatplotlibFigure):
            return plt.matplotlib(obj)
    except ImportError:
        pass

    # Bokeh
    try:
        from bokeh.model import Model as BokehModel

        if isinstance(obj, BokehModel):
            return plt.bokeh(obj)
    except ImportError:
        pass

    # Holoviews
    try:
        from holoviews.core import Dimensioned

        if isinstance(obj, Dimensioned):
            return plt.holoviews(obj)
    except ImportError:
        pass

    # Panel Viewable (e.g. the LazyRow/LazyColumn produced by combining plots
    # with + or |, or any raw Panel component)
    try:
        from panel.viewable import Viewable

        if isinstance(obj, Viewable):
            return plt.panel(obj)
    except ImportError:
        pass

    raise TypeError(
        f"Unsupported object: {type(obj)!r}. Expected a plot, a figure or a Panel component."
    )
