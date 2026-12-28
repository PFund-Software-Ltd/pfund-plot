from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from bokeh.document import Document

import importlib.util
from weakref import WeakSet

import panel as pn
from pfund_kit.utils import get_notebook_type

from pfund_plot.enums import NotebookType
from pfund_plot.utils.design import use_material_ui_design

# pages that are already set up
_pages: WeakSet[Document] = WeakSet()


def setup_panel() -> None:
    """Load the Panel extensions and settings pfund_plot needs."""
    # NOTE: data update in anywidget (backend=svelte) may have issues (especially in marimo) after loading panel extensions
    # if anywidget+svelte backend is not working, try to comment this out
    #
    # plotly/vega resolve to panel.models.* (bundled with Panel) — they don't import the
    # plotly/altair libs, so they're safe even when those optional extras aren't installed.
    # "ipywidgets" pulls in panel.io.ipywidget -> ipywidgets_bokeh, which is absent in WASM
    # (and where the anywidget/svelte backend isn't available anyway), so guard only that one.
    extensions = ["plotly", "vega"]
    if importlib.util.find_spec("ipywidgets_bokeh") is not None:
        extensions.append("ipywidgets")
    pn.extension(*extensions)
    if "ipywidgets" in extensions and get_notebook_type() == NotebookType.marimo:
        from pfund_plot.utils.marimo import restore_marimo_widget_hook

        restore_marimo_widget_hook()
    use_material_ui_design()
    # NOTE: this MUST be True, otherwise, some widgets won't work properly, e.g. candlestick widgets, slider and input will both trigger each other due to panel's async update, which leads to infinite loop.
    pn.config.throttled = (
        True  # If panel sliders and inputs should be throttled until release of mouse.
    )
    if (page := pn.state.curdoc) is not None:
        _pages.add(page)


def setup_page() -> None:
    """Set up Panel for the current page, if it isn't yet.

    With `plt serve`, the script runs on every page load and Panel keeps its extensions and
    settings per page, but pfund_plot is only imported on the first one.
    """
    from pfund_plot import config

    page = pn.state.curdoc
    if page is None or page in _pages:
        return
    setup_panel()
    # if the config isn't created yet, it applies its settings when it is
    if config._config is not None:
        config._config.apply_to_panel()
