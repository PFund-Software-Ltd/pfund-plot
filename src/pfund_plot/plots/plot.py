# pyright: reportAttributeAccessIssue=false, reportOptionalMemberAccess=false, reportConstantRedefinition=false, reportUnusedParameter=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, TypeIs, cast

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from holoviews.core import Dimensioned
    from narwhals.typing import IntoFrame
    from panel.pane import Pane
    from pfeed.market.feed import MarketFeed
    from pfeed.market.requests import MarketFeedStreamRequest

    from pfund_plot.plots.lazy import LazyPlot
    from pfund_plot.renderers.base import BaseRenderer
    from pfund_plot.typing import (
        Component,
        Control,
        Figure,
        Plot,
        RenderedResult,
        Style,
    )
    from pfund_plot.widgets.base import BaseStreamingWidget, BaseWidget


import asyncio
import importlib
import time

import narwhals as nw
import panel as pn
from panel.viewable import Viewable
from pfund_kit.style import RichColor, TextStyle, cprint

from pfund_plot.canvas import CANVASES, BaseCanvas
from pfund_plot.enums import DisplayMode, NotebookType, PlottingBackend
from pfund_plot.plots.lazy import BACKGROUND_STYLES, FIT_CONTENT_STYLESHEET
from pfund_plot.streaming import MarketFeedStream, is_feed
from pfund_plot.widgets.toolbox import Toolbox


class BasePlot:
    REQUIRED_COLS: ClassVar[list[str] | None] = None
    # Columns that are used when present but not required; missing ones are silently skipped.
    OPTIONAL_COLS: ClassVar[list[str]] = []
    REQUIRED_DATA: ClassVar[bool] = True
    SUPPORTED_BACKENDS: ClassVar[list[PlottingBackend] | None] = None
    SUPPORT_STREAMING: ClassVar[bool] = False
    SUPPORTED_WIDGETS: ClassVar[list[type[BaseWidget]] | None] = None
    SUPPORTED_STREAMING_WIDGETS: ClassVar[list[type[BaseStreamingWidget]] | None] = None
    _ChosenWidgetClasses: ClassVar[list[type[BaseWidget]]] = []
    _ChosenStreamingWidgetClasses: ClassVar[list[type[BaseStreamingWidget]]] = []
    # Wrapper class like CandlestickStyle, used to access the style() function based on backend
    style: ClassVar[Any | None] = None
    # Wrapper class like CandlestickControl, used to access the control() function based on backend
    control: ClassVar[Any | None] = None
    # NOTE: not ClassVar, these are the class-level settings that every instance starts from and then overrides
    _style: Style | None = None  # actual style dictionary
    _control: Control | None = None  # actual control dictionary
    _backend: PlottingBackend | None = None
    _mode: DisplayMode | None = None

    def __new__(cls, *args: Any, **kwargs: Any) -> LazyPlot:
        from pfund_plot.plots.lazy import LazyPlot
        from pfund_plot.utils.setup import setup_page

        setup_page()
        instance: BasePlot = object.__new__(cls)
        # manually call __init__ to initialize the instance
        instance.__init__(*args, **kwargs)
        return LazyPlot(instance)

    def __deepcopy__(self, memo: dict) -> BasePlot:
        from copy import deepcopy

        cls = type(self)
        # bypass __new__ which would call __init__ and wrap in LazyPlot
        new = object.__new__(cls)
        memo[id(self)] = new
        for k, v in self.__dict__.items():
            setattr(new, k, deepcopy(v, memo))
        return new

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        class_name = cls.__name__
        assert cls.SUPPORTED_BACKENDS is not None, (
            f"SUPPORTED_BACKENDS is not defined for class {class_name}"
        )
        if cls.SUPPORTED_WIDGETS is not None:
            cls._ChosenWidgetClasses = list(cls.SUPPORTED_WIDGETS)
        if cls.SUPPORTED_STREAMING_WIDGETS is not None:
            cls._ChosenStreamingWidgetClasses = list(cls.SUPPORTED_STREAMING_WIDGETS)
        for backend in cls.SUPPORTED_BACKENDS:
            if cls.style is not None:
                assert hasattr(cls.style, backend.value), (
                    f"style for {backend} is not defined for class {class_name}"
                )
            if cls.control is not None:
                assert hasattr(cls.control, backend.value), (
                    f"control for {backend} is not defined for class {class_name}"
                )

    def __init__(
        self,
        data: IntoFrame | MarketFeed | None = None,
        x: str | None = None,
        y: str | list[str] | None = None,
        callback: Callable[..., Any] | None = None,
        name: str | None = None,
        plot_kwargs: dict[str, Any] | None = None,
        **reactive_params: Any,
    ):
        """
        Args:
            data: The dataframe for static plot or pfeed's feed object for streaming plot
            x: the column name of the x-axis, if None, will use the index or the first column of the dataframe
            y: the column name of the y-axis, if None, will plot all numeric columns of the dataframe
            callback: A reactive callback function. When provided with **reactive_params,
                      auto-creates widgets that re-fetch data on change.
            name: Display name for this plot (used as label when widgets are shown alongside overlays).
                  Defaults to the class name lowercased (e.g. "candlestick", "line").
            plot_kwargs: keyword arguments for the plot function.
                e.g. if the plot function is hvplot.line, plot_kwargs will be passed to hvplot.line(**plot_kwargs)
            **reactive_params: name=value pairs for reactive widgets (e.g. ticker=["BTC", "ETH"]).
                               Requires callback to be set.
        """
        from pfund_kit.utils import get_notebook_type

        from pfund_plot.utils import import_hvplot_df_module, match_df_with_data_tool

        if self.REQUIRED_DATA:
            assert data is not None, (
                f"{self._class_name} requires either a dataframe or a feed"
            )

        # check if data is a dataframe or a feed
        self._df: nw.DataFrame[Any] | None = None
        native_df: IntoFrame | None = None
        self._stream: MarketFeedStream | None = None
        if is_feed(data):
            assert self.SUPPORT_STREAMING, (
                f"{self._class_name} does not support streaming"
            )
            self._stream = MarketFeedStream(self, cast("MarketFeed", data))
        elif data is not None:
            import_hvplot_df_module(match_df_with_data_tool(data))
            native_df = data
        self.name: str = name or self._class_name
        self._toolbox = Toolbox(self, reactive_params, callback)
        self._x: str | None = x
        self._y: str | list[str] | None = y
        if native_df is not None:
            self._df = self._standardize_df(native_df)
            self._x = self._derive_x_col(self._df, self._x)
        self._plot_kwargs: dict[str, Any] = plot_kwargs or {}
        self._pane_kwargs: dict[str, Any] = {}
        self._plot: Plot | None = None
        self._pane: Pane | None = None
        self._component: Component | None = None
        self._overlays: list[BasePlot] = []
        self._holoviews_opts: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
        self._parent_plot: BasePlot | None = (
            None  # set when this plot is used as an overlay
        )

        self._notebook_type: NotebookType | None = get_notebook_type()

        cls = self.__class__
        if cls._backend is None:
            cls.set_backend(cls.get_supported_backends()[0])
        if cls._mode is None:
            cls.set_mode(
                DisplayMode.notebook if self._notebook_type else DisplayMode.browser
            )

        assert cls._backend is not None, "class-level backend is not set"
        assert cls._mode is not None, "class-level mode is not set"

        # Initialize instance variables
        self._backend = None
        self._mode = None
        self._style = None
        self._control = None
        self._canvas: BaseCanvas  # set in _set_backend()
        self._renderer: BaseRenderer  # set in _set_mode()
        self._set_backend(cls._backend)
        self._set_mode(cls._mode)

    @staticmethod
    def _is_hvplot(plot: object) -> TypeIs[Dimensioned]:
        from holoviews.core import Dimensioned

        return isinstance(plot, Dimensioned)

    @property
    def _class_name(self) -> str:
        return self.__class__.__name__.lower()

    def _standardize_df(self, df: IntoFrame) -> nw.DataFrame[Any]:
        import datetime

        nw_df = nw.from_native(df)
        if isinstance(nw_df, nw.LazyFrame):
            nw_df = nw_df.collect()

        if self.REQUIRED_COLS:
            missing_cols = [
                col for col in self.REQUIRED_COLS if col not in nw_df.columns
            ]
            if missing_cols:
                raise ValueError(f"Missing required columns: {missing_cols}")

        # find a date-like column (case-insensitive) and ensure it's a proper datetime type
        col_lookup = {col.lower(): col for col in nw_df.columns}
        date_col: str | None = None
        for alias in ("date", "datetime", "timestamp"):
            if alias in col_lookup:
                date_col = col_lookup[alias]
                break
        if date_col is not None and nw_df.shape[0] > 0:
            date_value = nw_df.select(date_col).row(0)[0]
            if not isinstance(date_value, datetime.datetime):
                try:
                    nw_df = nw_df.with_columns(
                        nw.col(date_col).str.to_datetime(format=None),
                    )
                except Exception as err:
                    raise TypeError(
                        f"Column '{date_col}' cannot be converted to datetime (got {type(date_value).__name__})"
                    ) from err
            # normalize to naive UTC — Panel/Bokeh widgets don't handle tz-aware datetimes consistently
            date_dtype = nw_df.collect_schema()[date_col]
            if hasattr(date_dtype, "time_zone") and date_dtype.time_zone is not None:
                nw_df = nw_df.with_columns(
                    nw.col(date_col)
                    .dt.convert_time_zone("UTC")
                    .dt.replace_time_zone(None)
                )
        return nw_df

    def _add_overlay(self, overlay: BasePlot):
        self._overlays.append(overlay)

    def _add_opts(self, args: tuple[Any, ...], kwargs: dict[str, Any]):
        self._holoviews_opts.append((args, kwargs))

    def _update_df(self, df: nw.DataFrame[Any]):
        self._df = df

    def _create_component(self) -> None:
        if self._style:
            height = self._style.get("total_height")
            width = self._style.get("width")
            # `title` is always present in the style dict (defaults to ""), so
            # `.get("title", self.name)` would never fall back. Treat an empty
            # title as "no title" so the component name (used as the tab label
            # in plt.tabs) falls back to the plot's name, e.g. "line".
            name = self._style.get("title") or self.name
        else:
            height = None
            width = None
            name = self.name
        self._component = pn.Column(
            self._pane,
            name=name,
            sizing_mode=self._get_sizing_mode(height, width),
            height=height,
            width=width,
        )

    @classmethod
    def get_supported_backends(cls) -> list[PlottingBackend]:
        return cast(list[PlottingBackend], cls.SUPPORTED_BACKENDS)

    @classmethod
    def get_required_cols(cls) -> list[str]:
        if cls.REQUIRED_COLS is None:
            return []
        return cls.REQUIRED_COLS

    @classmethod
    def get_supported_widgets(cls) -> list[type[BaseWidget]]:
        if cls.SUPPORTED_WIDGETS is None:
            return []
        return cls.SUPPORTED_WIDGETS

    @classmethod
    def get_supported_streaming_widgets(cls) -> list[type[BaseStreamingWidget]]:
        if cls.SUPPORTED_STREAMING_WIDGETS is None:
            return []
        return cls.SUPPORTED_STREAMING_WIDGETS

    @classmethod
    def is_support_streaming(cls) -> bool:
        return cls.SUPPORT_STREAMING

    def is_streaming(self):
        return self._stream is not None

    def is_in_notebook_mode(self) -> bool:
        return self._mode == DisplayMode.notebook

    @staticmethod
    def _derive_y_cols(
        df: nw.DataFrame[Any], x: str | None, y: str | list[str] | None
    ) -> list[str]:
        if y is None:
            y_cols = [c for c in df.columns if c != x]
        elif isinstance(y, str):
            y_cols = [y]
        else:
            y_cols = y
        return y_cols

    @staticmethod
    def _derive_x_col(df: nw.DataFrame[Any], x: str | None) -> str | None:
        x_col = x
        native_df = df.to_native()
        if x is None:
            if "date" in df.columns:
                # auto-resolve x to 'date' column when not specified,
                # ensures consistent axis dimensions across overlays
                x_col = "date"
            elif hasattr(native_df, "index") and native_df.index.name is not None:
                x_col = native_df.index.name
        return x_col

    def _create(self):
        if self._pane is None:
            self._create_pane()
        if self._component is None:
            self._create_component()
            for overlay in self._overlays:
                overlay._parent_plot = self
            self._component = self._toolbox.attach(cast("Component", self._component))
            # svelte without widgets in marimo is a mo.vstack, the chart draws its own background
            if isinstance(self._component, Viewable):
                self._component.styles = {
                    **BACKGROUND_STYLES,
                    **self._component.styles,
                }
                self._component.stylesheets = [
                    *self._component.stylesheets,
                    FIT_CONTENT_STYLESHEET,
                ]

    def _add_periodic_callback(self, callback: Callable[..., Any]):
        """Add a periodic callback to the renderer.
        Args:
            periodic_callback: The periodic callback to add.
                it is created by `panel.state.add_periodic_callback`.
        """
        assert self._control is not None, "control is not set"
        periodic_callback = pn.state.add_periodic_callback(
            callback,
            period=self._control["update_interval"],  # in ms
            start=False,
        )
        self._renderer.add_periodic_callback(periodic_callback)

    def _check_streaming_request(self, request: MarketFeedStreamRequest) -> None:
        """Check if the plot can draw the requested streaming data."""
        resolution = request.target_resolution
        if resolution.is_bar():
            cols = ["open", "high", "low", "close", "volume"]
        elif resolution.is_tick():
            cols = ["price", "volume"]
        else:
            raise ValueError(f"Unsupported resolution: {resolution}")
        assert self._y is None or self._y in cols, (
            f"y must be one of {cols} when streaming {resolution} data"
        )

    def _get_streams(self) -> list[MarketFeedStream]:
        """The streams of the plot and its overlays."""
        streams = [self._stream] if self._stream is not None else []
        for overlay in self._overlays:
            streams.extend(overlay._get_streams())
        return streams

    def _start_streaming(self) -> None:
        streams = self._get_streams()
        # NOTE: plots can share the same feed, so connect all of them before running it (once),
        # a running feed can't be connected to
        for stream in streams:
            stream.connect()
        for stream in {id(stream.feed): stream for stream in streams}.values():
            stream.run()

    def _is_streaming_ready(self) -> bool:
        """Whether there is enough data to draw the plot and its overlays."""
        if self._stream is not None and not self._stream.is_ready():
            return False
        return all(overlay._is_streaming_ready() for overlay in self._overlays)

    def _poll_until_streaming_ready(self) -> Iterator[None]:
        """Yield every time there is not enough data, the caller decides how to wait (sync or async)."""
        while not self._is_streaming_ready():
            cprint(
                "Not enough data to plot, waiting for streaming data...",
                style=TextStyle.BOLD + RichColor.YELLOW,
            )
            yield

    def _wait_for_streaming_ready(self) -> None:
        for _ in self._poll_until_streaming_ready():
            time.sleep(1)

    async def _wait_for_streaming_ready_async(self) -> None:
        for _ in self._poll_until_streaming_ready():
            await asyncio.sleep(1)

    def _render(self) -> RenderedResult:
        self._create()
        return self._renderer.render(cast("Component", self._component))

    def _render_sync(self) -> RenderedResult:
        if self.is_streaming():
            self._start_streaming()
            # NOTE: when streaming, need to wait for enough data before creating plot/pane etc.
            # otherwise the e.g. x-axis might be wrong and cannot be fixed once it's served
            self._wait_for_streaming_ready()
        return self._render()

    async def _render_async(self) -> RenderedResult:
        if self.is_streaming():
            self._start_streaming()
            await self._wait_for_streaming_ready_async()
        return self._render()

    @classmethod
    def set_style(cls, style: Style | None = None):
        """Set the class-level style, new plots start from it."""
        if cls._backend is None:
            cls.set_backend(cls.get_supported_backends()[0])
        assert cls._backend is not None, "class-level backend is not set"
        cls._style = cls._create_style(style, cls._backend, cls.style)

    @staticmethod
    def _create_style(
        style: Style | None, backend: PlottingBackend, style_wrapper
    ) -> Style | None:
        if style_wrapper is None:
            return None

        default_style = getattr(style_wrapper, backend.value)()

        if style is None:
            return default_style

        if not isinstance(style, dict):
            raise ValueError("style must be a dictionary")

        return {**default_style, **style}

    def _set_style(self, style: Style | None = None):
        """Set the instance-level style for the plot.

        Args:
            style: updates the current style, if None, reset to the class-level style.
        """
        cls = type(self)
        if style is None:
            # the class-level style belongs to the class-level backend, other backends have different defaults
            if self._backend == cls._backend:
                style = cls._style
        elif self._style is not None:
            style = {**self._style, **style}
        assert self._backend is not None, "backend is not set"
        self._style = self._create_style(style, self._backend, self.style)

    @classmethod
    def set_control(cls, control: Control | None = None):
        """Set the class-level control, new plots start from it."""
        if cls._backend is None:
            cls.set_backend(cls.get_supported_backends()[0])
        assert cls._backend is not None, "class-level backend is not set"
        cls._control = cls._create_control(control, cls._backend, cls.control)

    @staticmethod
    def _create_control(
        control: Control | None, backend: PlottingBackend, control_wrapper
    ) -> Control | None:
        if control_wrapper is None:
            return None

        default_control = getattr(control_wrapper, backend.value)()

        if control is None:
            return default_control

        if not isinstance(control, dict):
            raise ValueError("control must be a dictionary")

        return {**default_control, **control}

    def _set_control(self, control: Control | None = None):
        """Set the instance-level control for the plot.

        Args:
            control: updates the current control, if None, reset to the class-level control.
        """
        cls = type(self)
        if control is None:
            # the class-level control belongs to the class-level backend, other backends have different defaults
            if self._backend == cls._backend:
                control = cls._control
        elif self._control is not None:
            control = {**self._control, **control}
        assert self._backend is not None, "backend is not set"
        self._control = self._create_control(control, self._backend, self.control)

    @classmethod
    def set_backend(cls, backend: PlottingBackend | str):
        supported_backends = cls.get_supported_backends()
        assert backend in supported_backends, (
            f"Backend {backend} is not in supported backends: {supported_backends}"
        )
        original_backend = cls._backend
        cls._backend = PlottingBackend[backend.lower()]
        is_backend_changed = original_backend != cls._backend
        # reset style and control if backend is changed
        if is_backend_changed or cls._style is None:
            cls.set_style()
        if is_backend_changed or cls._control is None:
            cls.set_control()

    def _set_backend(self, backend: PlottingBackend | str):
        """Set the instance-level backend for the plot."""
        supported_backends = self.get_supported_backends()
        assert backend in supported_backends, (
            f"Backend {backend} is not in supported backends: {supported_backends}"
        )
        original_backend = self._backend
        self._backend = PlottingBackend[backend.lower()]
        is_backend_changed = original_backend != self._backend
        if is_backend_changed:
            self._canvas = CANVASES[self._backend](self)
        # reset style and control if backend is changed
        if is_backend_changed or self._style is None:
            self._set_style()
        if is_backend_changed or self._control is None:
            self._set_control()

    @classmethod
    def set_mode(cls, mode: DisplayMode | str):
        assert mode in DisplayMode.__members__, (
            f"Mode {mode} is not in supported modes: {DisplayMode}"
        )
        cls._mode = DisplayMode[mode.lower()]

    def _set_mode(self, mode: DisplayMode | str):
        """Set the instance-level mode for the plot."""
        assert mode in DisplayMode.__members__, (
            f"Mode {mode} is not in supported modes: {DisplayMode}"
        )
        self._mode = DisplayMode[mode.lower()]
        self._set_renderer()

    @classmethod
    def remove_widgets(
        cls, *WidgetClasses: type[BaseWidget | BaseStreamingWidget]
    ) -> None:
        for WidgetClass in WidgetClasses:
            if WidgetClass in cls._ChosenWidgetClasses:
                cls._ChosenWidgetClasses.remove(cast("type[BaseWidget]", WidgetClass))
            if WidgetClass in cls._ChosenStreamingWidgetClasses:
                cls._ChosenStreamingWidgetClasses.remove(
                    cast("type[BaseStreamingWidget]", WidgetClass)
                )

    def _set_renderer(self):
        if self._mode == DisplayMode.notebook:
            from pfund_plot.renderers.notebook import NotebookRenderer

            self._renderer = NotebookRenderer()
        elif self._mode == DisplayMode.browser:
            from pfund_plot.renderers.browser import BrowserRenderer

            self._renderer = BrowserRenderer()
        elif self._mode == DisplayMode.desktop:
            from pfund_plot.renderers.desktop import DesktopRenderer

            self._renderer = DesktopRenderer()

    @property
    def _plot_func(self) -> Callable[..., Any]:
        """Runs the plot function for the current backend."""
        module_path = f"pfund_plot.plots.{self._class_name}.{self._backend}"
        module = importlib.import_module(module_path)
        return module.plot

    @property
    def figure(self) -> Figure:
        if self._plot is None:
            self._create_plot()
        return self._canvas.get_figure()

    def _is_using_marimo_svelte_combo(self) -> bool:
        return (
            self._backend == PlottingBackend.svelte
            and self._mode == DisplayMode.notebook
            and self._notebook_type == NotebookType.marimo
        )

    @staticmethod
    def _get_sizing_mode(height: int | None, width: int | None) -> str | None:
        if height is None and width is None:
            return "stretch_both"
        elif height is None:
            return "stretch_height"
        elif width is None:
            return "stretch_width"
        else:
            return None

    def _build_plot(self, df: nw.DataFrame[Any] | None = None) -> Plot:
        """Returns a plot object for the given data, composing overlays and opts if any."""
        df = df if df is not None else self._df
        result: Any = self._plot_func(
            df=df,
            x=self._x,
            y=self._y,
            style=self._style,
            control=self._control,
            **self._plot_kwargs,
        )
        if self._overlays:
            for overlay in self._overlays:
                overlay_plot = overlay._build_plot()
                if not self._is_hvplot(overlay_plot):
                    raise TypeError("Operation '*' only supports Holoviews plots.")
                result = result * overlay_plot
            # otherwise the title, axis labels and height of the last overlay are used
            if self._style:
                result = result.opts(
                    **{
                        key: self._style[key]
                        for key in ("title", "xlabel", "ylabel", "height")
                        if key in self._style
                    }
                )
        if self._holoviews_opts and self._is_hvplot(result):
            for args, kwargs in self._holoviews_opts:
                result = result.opts(*args, **kwargs)
        return result

    def _create_plot(self):
        self._plot = self._build_plot(df=self._df)

    def _create_pane(self):
        # num_data is the initial value of the DatetimeRangeWidget slider, so it
        # only applies when widgets are active. With widgets disabled there is no
        # slider to reveal the rest of the data, so show the full df instead.
        if (
            self._df is not None
            and self._control
            and self._control.get("num_data") is not None
            and self._toolbox.is_enabled()
        ):
            df = self._df.tail(self._control["num_data"])
        else:
            df = self._df

        if self._plot is None:
            self._create_plot()

        self._pane = self._canvas.create_pane(df)

    def _is_overlay(self) -> bool:
        return self._parent_plot is not None

    def _update_pane(self, df: nw.DataFrame[Any]):
        if self._is_overlay():
            self._update_df(df)
            # NOTE: the overlay has no rendered pane — it's composited inside the parent's chart.
            # Redrawing the parent will call _build_plot → overlay._build_plot() with the updated overlay._df.
            cast("BasePlot", self._parent_plot)._canvas.redraw()
            return
        if self._pane is None:
            self._create_pane()
        self._canvas.update(df)
