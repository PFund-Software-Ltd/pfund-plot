from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from anywidget import AnyWidget


def connect_anywidget_to_marimo(widget: AnyWidget) -> None:
    """Give the widget a marimo comm, so that its state reaches the frontend.

    marimo and Panel both hook into ipywidgets globally to create the comms of new widgets,
    the last one loaded wins. pfund_plot loads Panel's "ipywidgets" extension, so widgets get
    Panel's placeholder comm, which sends nothing, and marimo's frontend fails with
    "Model not found for key ...".
    """
    # NOTE: private API, marimo has no public way to do this
    from marimo._plugins.ui._impl.anywidget.init import init_marimo_widget
    from marimo._plugins.ui._impl.comm import MarimoComm

    if not isinstance(widget.comm, MarimoComm):
        init_marimo_widget(widget)
