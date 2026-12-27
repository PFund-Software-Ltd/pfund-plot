from __future__ import annotations

import panel as pn


def use_material_ui_design() -> None:
    """Use Panel's Material UI design, unless the user has already chosen another one.

    It also restyles the classic widgets, so that they match the ones from pn.ui.
    """
    from panel.theme import DarkTheme
    from panel.ui.theme import MuiDarkTheme

    # NOTE: as of panel-material-ui 0.18.0, MuiDarkTheme uses the light theme for bokeh plots,
    # so charts are white in dark mode. Use the one from Panel's default dark theme.
    # TODO: remove this once it is fixed in panel-material-ui
    MuiDarkTheme.param["bokeh_theme"].default = DarkTheme.param["bokeh_theme"].default

    _ = pn.config.set_if_unset(design="material-ui")
