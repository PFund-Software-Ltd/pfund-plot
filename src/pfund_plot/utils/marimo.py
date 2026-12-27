from __future__ import annotations


def restore_marimo_widget_hook() -> None:
    """Let marimo create the comms of new widgets again, so that their state reaches the frontend.

    marimo and Panel both hook into ipywidgets globally to create the comms of new widgets,
    the last one loaded wins. Loading Panel's "ipywidgets" extension therefore breaks ALL widgets
    created afterwards in the notebook, not only the ones from pfund_plot, e.g. the marimo-lens widget
    marimo adds to the cell that imports marimo. They get Panel's placeholder comm, which sends nothing,
    and marimo's frontend fails with "Model not found for key ...".

    Panel doesn't need the hook, pn.pane.IPyWidget creates the comm when it is rendered.
    """
    from ipywidgets import Widget

    # NOTE: private API, marimo has no public way to do this
    from marimo._plugins.ui._impl.anywidget.init import init_marimo_widget

    Widget.on_widget_constructed(init_marimo_widget)
