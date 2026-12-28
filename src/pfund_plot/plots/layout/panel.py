# pyright: reportUnusedParameter=false, reportArgumentType=false
from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pfund_plot.plots.lazy import LazyPlot

import math

import panel as pn
from panel.layout.gridstack import GridStack

__all__ = ["control", "plot", "style"]
DEFAULT_NUM_COLS = 3
MIN_ROW_HEIGHT = 540  # in px, fits a plot with the default height and its widgets


def style():
    return locals()


def control(
    num_cols: int = DEFAULT_NUM_COLS,
    allow_drag: bool = True,
    allow_resize: bool = True,
    linked_axes: bool = True,
):
    return locals()


def plot(
    *plots: LazyPlot, style: dict[str, Any], control: dict[str, Any], **kwargs: Any
) -> GridStack:
    pn.extension("gridstack")

    gstack = GridStack(
        sizing_mode="stretch_both",
        allow_drag=control["allow_drag"],
        allow_resize=control["allow_resize"],
    )

    grid_specs = [plot._grid_spec for plot in plots if plot._grid_spec is not None]
    if len(grid_specs) == len(plots):
        for plot, (row_slice, col_slice) in zip(plots, grid_specs, strict=True):
            gstack[row_slice, col_slice] = plot.component
    else:
        num_plots = len(plots)
        num_cols = control["num_cols"]
        num_rows = math.ceil(num_plots / num_cols)
        # GridStack divides its height by the number of rows, so it needs to be tall enough to not cut off the plots.
        # NOTE: gstack.min_height doesn't work, it is overridden by FIT_CONTENT_STYLESHEET
        gstack.styles = {"height": f"max(100%, {num_rows * MIN_ROW_HEIGHT}px)"}
        for i in range(num_plots):
            gstack[i // num_cols, i % num_cols] = plots[i].component
    return gstack
