from __future__ import annotations

from typing import Any, ClassVar

from pathlib import Path

import panel as pn
from pfund_kit.config import Configuration

from pfund_plot.enums import PanelDesign, PanelTheme

__all__ = [
    "configure",
    "get_config",
]


project_name = "pfund_plot"
_config: PFundPlotConfig | None = None


def get_config() -> PFundPlotConfig:
    """Lazy singleton - only creates config when first called."""
    global _config
    if _config is None:
        _config = PFundPlotConfig()
    return _config


def configure(
    data_path: str | Path | None = None,
    log_path: str | Path | None = None,
    cache_path: str | Path | None = None,
    disable_widgets: bool | None = None,
    theme: PanelTheme | str | None = None,
    design: PanelDesign | str | None = None,
    persist: bool = False,
) -> PFundPlotConfig:
    """Configures the global config object.
    It will override the existing config values from the existing config file or the default values.
    Args:
        data_path: Path to the data directory.
        log_path: Path to the log directory.
        cache_path: Path to the cache directory.
        disable_widgets: Whether to hide the widgets in all plots. default is False.
        theme: the theme to use for the panel, equivalent to pn.config.theme. default is 'default'.
        design: the design to use for the panel, equivalent to pn.config.design. default is 'material-ui'.
        persist: If True, the config will be saved to the config file.
    """
    from pfund_plot.utils.setup import setup_page

    setup_page()
    config = get_config()
    config_dict = config.to_dict()

    # Apply updates for non-None values
    for k in config_dict:
        v = locals().get(k)
        if v is not None:
            if "_path" in k:
                v = Path(v)
            elif k == "theme":
                v = PanelTheme[v.lower()]
            elif k == "design":
                v = PanelDesign[v.lower().replace("-", "_")]
            setattr(config, k, v)

    # the config object only stores them, Panel needs to be told
    if theme is not None:
        pn.extension(theme=config.theme)
    if design is not None:
        pn.extension(design=config.design)

    config.ensure_dirs()

    if persist:
        config.save()

    return config


class PFundPlotConfig(Configuration):
    DEFAULT_FILES: ClassVar[dict[str, bool]] = {}

    def __init__(self):
        super().__init__(project_name=project_name, source_file=__file__)

    def _initialize_from_data(self):
        assert isinstance(self._data, dict), "self._data is not a dict"

        self.disable_widgets: bool = self._data.get("disable_widgets", False)
        self.theme = self._data.get("theme", PanelTheme.default)
        self.design = self._data.get("design", PanelDesign.material_ui)
        self.apply_to_panel()

    def apply_to_panel(self) -> None:
        """Apply the theme and design to Panel, for the current page only if there is one."""
        # NOTE: the config is created lazily, i.e. possibly after the user has called e.g.
        # pn.extension(theme="dark"). The config file always has a theme and a design, so
        # don't apply Panel's defaults, they would reset what the user has set.
        if self.theme != PanelTheme.default:
            pn.extension(theme=self.theme)
        if self.design != PanelDesign.material_ui:
            pn.extension(design=self.design)

    def to_dict(self) -> dict[str, Any]:
        return {
            **super().to_dict(),
            "disable_widgets": self.disable_widgets,
            "theme": self.theme,
            "design": self.design,
        }

    def prepare_docker_context(self):
        """Prepare docker context (e.g. env variables) before running compose.yaml"""
        pass
