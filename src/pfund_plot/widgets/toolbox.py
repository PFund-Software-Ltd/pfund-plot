# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false, reportPrivateUsage=false
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal, cast

if TYPE_CHECKING:
    from collections.abc import Callable

    import narwhals as nw
    from panel.widgets.base import WidgetBase as PanelWidget

    from pfund_plot.plots.plot import BasePlot
    from pfund_plot.typing import Component
    from pfund_plot.widgets.base import BaseStreamingWidget, BaseWidget

    WidgetKind = Literal["widgets", "streaming_widgets"]

import panel as pn
from panel.widgets.base import WidgetBase

WIDGET_WIDTH = 200


def infer_widget(name: str, value: Any) -> PanelWidget:
    """Infer and create a Panel widget from a reactive param's name and value.

    The value's Python type determines which widget is created:
        Panel widget    → used as-is (escape hatch for full customization)
        list            → Select dropdown (first item is default)
        (min, max, val) → IntSlider if val is int, FloatSlider if float
        bool            → Switch
        str             → TextInput

    The param name is used as the widget label,
    with underscores replaced by spaces and title-cased (e.g. 'num_bars' → 'Num Bars').
    """
    # NOTE: not pn.widgets.Widget, some pn.ui widgets (e.g. TextInput, Switch) don't inherit from it
    if isinstance(value, WidgetBase):
        return value
    label = name.replace("_", " ").title()
    if isinstance(value, list):
        # NOTE: not pn.ui.Select, its menu can't be used when the plot is shown more than once,
        # e.g. in two notebook cells, because the menus of all the copies open together
        return pn.widgets.Select(
            label=label, options=value, value=value[0], width=WIDGET_WIDTH
        )
    if isinstance(value, tuple) and len(value) == 3:
        min_val, max_val, default = value
        SliderClass = (
            pn.ui.FloatSlider if isinstance(default, float) else pn.ui.IntSlider
        )
        return SliderClass(
            label=label,
            start=min_val,
            end=max_val,
            value=default,
            size="small",
            width=WIDGET_WIDTH,
        )
    # NOTE: bool check must come before any future int check, since bool is a subclass of int
    if isinstance(value, bool):
        return pn.ui.Switch(label=label, value=value)
    if isinstance(value, str):
        return pn.ui.TextInput(
            label=label, value=value, size="small", width=WIDGET_WIDTH
        )
    raise ValueError(
        f"Cannot create widget from {type(value).__name__} for param '{name}'. "
        + "Pass a list, tuple (min, max, default), bool, str, or a Panel widget."
    )


class Toolbox:
    """All the widgets around one plot: creates them, updates them and places them around the chart.

    There are three kinds of widgets:
        widgets: control the data shown in the plot, e.g. DatetimeRangeWidget, placed below the chart
        streaming_widgets: control the stream shown in the plot, e.g. TickerSelectWidget, placed above the chart
        reactive_widgets: created from the plot's reactive params, re-fetch data using the callback
            when their values change, placed above the chart

    Overlays have their own toolboxes. If an overlay has the same widget as its parent plot,
    they are merged so that one widget controls both. Otherwise, the overlay's widgets
    are shown separately with a label.
    """

    def __init__(
        self,
        plot: BasePlot,
        reactive_params: dict[str, Any],
        reactive_callback: Callable[..., Any] | None,
    ):
        if reactive_params:
            assert reactive_callback is not None, (
                "callback is required when reactive_params are provided"
            )
            assert not plot.is_streaming(), (
                "reactive params are not supported with streaming feed"
            )
        self._plot = plot
        self._reactive_params = reactive_params
        self._reactive_callback = reactive_callback
        self._widget_classes: list[type[BaseWidget]] = list(plot._ChosenWidgetClasses)
        self._streaming_widget_classes: list[type[BaseStreamingWidget]] = list(
            plot._ChosenStreamingWidgetClasses
        )
        self.widgets: dict[type[BaseWidget], BaseWidget] = {}
        self.streaming_widgets: dict[
            type[BaseStreamingWidget], BaseStreamingWidget
        ] = {}
        self.reactive_widgets: dict[str, PanelWidget] = {}

    @property
    def _overlays(self) -> list[Toolbox]:
        return [overlay._toolbox for overlay in self._plot._overlays]

    def is_enabled(self) -> bool:
        """Whether interactive widgets are active for this plot."""
        from pfund_plot.config import get_config

        control = self._plot._control
        return not (
            get_config().disable_widgets
            or control is None
            or not control.get("widgets", True)
        )

    def has_widgets(self) -> bool:
        return bool(self.widgets or self.streaming_widgets or self.reactive_widgets)

    def remove(self, *WidgetClasses: type[BaseWidget | BaseStreamingWidget]) -> None:
        for WidgetClass in WidgetClasses:
            if WidgetClass in self._widget_classes:
                self._widget_classes.remove(cast("type[BaseWidget]", WidgetClass))
            if WidgetClass in self._streaming_widget_classes:
                self._streaming_widget_classes.remove(
                    cast("type[BaseStreamingWidget]", WidgetClass)
                )

    def create_widgets(self) -> None:
        """Create the widgets and streaming widgets that don't exist yet."""
        if not self.is_enabled():
            return

        plot = self._plot
        for WidgetClass in self._widget_classes:
            assert plot._df is not None, "no data to create the widgets from"
            assert plot._control is not None, "control is not set"
            has_required_cols = all(
                col in plot._df.columns for col in WidgetClass.REQUIRED_COLS or []
            )
            if WidgetClass not in self.widgets and has_required_cols:
                self.widgets[WidgetClass] = WidgetClass(
                    plot._df, plot._control, plot._update_pane
                )

        if plot._stream is not None:
            for WidgetClass in self._streaming_widget_classes:
                if WidgetClass not in self.streaming_widgets:
                    self.streaming_widgets[WidgetClass] = WidgetClass(
                        plot._stream.dfs,
                        plot._stream.active_key,
                        plot._stream.set_active_key,
                    )

    def create_reactive_widgets(self) -> None:
        """Create Panel widgets from reactive params. Binding is deferred to _attach_reactive_widgets."""
        for name, value in self._reactive_params.items():
            if name not in self.reactive_widgets:
                self.reactive_widgets[name] = infer_widget(name, value)

    def update(self, df: nw.DataFrame[Any]) -> None:
        """Update the widgets using the newly received streaming data."""
        if not self.widgets and not self.streaming_widgets:
            self.create_widgets()
        for widget in self.widgets.values():
            widget.update_df(df)
        if self._plot._stream is not None:
            for widget in self.streaming_widgets.values():
                widget.update_streaming_state(self._plot._stream.dfs)

    def attach(self, component: Component) -> Component:
        """Place the widgets of the plot and its overlays around the component.

        Returns:
            the component including the widgets.
        """
        for toolbox in [self, *self._overlays]:
            if not toolbox.widgets and not toolbox.streaming_widgets:
                toolbox.create_widgets()
            toolbox.create_reactive_widgets()
        component = self._attach_widgets(component, "widgets", position="bottom")
        component = self._attach_widgets(component, "streaming_widgets", position="top")
        component = self._attach_reactive_widgets(component)
        return component

    @staticmethod
    def _add_group(
        component: Component,
        widget_objects: list[PanelWidget],
        label: str = "",
        position: Literal["top", "bottom"] = "bottom",
    ) -> Component:
        """Add a group of widget objects to the component, optionally with a label header.

        Args:
            position: "bottom" appends after the plot, "top" inserts before it.
        """
        if not widget_objects:
            return component
        items: list[Any] = list(widget_objects)
        if label:
            items.insert(0, pn.pane.Markdown(f"**{label}**"))
        group = pn.FlexBox(*items, align_items="center", justify_content="center")
        if not isinstance(component, pn.Column):
            component = pn.Column(component)
        if position == "top":
            component.insert(0, group)
        else:
            component.append(group)
        return component

    def _merge_with_overlays(self, kind: WidgetKind) -> set[type]:
        """Merge the plot's widgets with its overlays' widgets of the same class.

        For each widget, if an overlay has the same widget class and
        can_merge_with returns True, register the overlay as a participant
        (one widget controls both).

        Returns:
            the widget classes that were merged, so that they can be skipped
            when adding the overlays' own widgets.
        """
        merged: set[type] = set()
        for WidgetClass, widget in getattr(self, kind).items():
            for overlay in self._overlays:
                overlay_widget = getattr(overlay, kind).get(WidgetClass)
                if overlay_widget is not None and widget.can_merge_with(overlay_widget):
                    widget.add_overlay(overlay_widget)
                    merged.add(WidgetClass)
        return merged

    def _attach_widgets(
        self,
        component: Component,
        kind: WidgetKind,
        position: Literal["top", "bottom"],
    ) -> Component:
        """Attach one kind of widgets, the unmerged ones of the overlays are added first, each with a label."""
        merged = self._merge_with_overlays(kind)
        has_unmerged = False
        for overlay in self._overlays:
            overlay_objects = [
                widget_object
                for WidgetClass, widget in getattr(overlay, kind).items()
                if WidgetClass not in merged
                for widget_object in widget.get_panel_objects()
            ]
            has_unmerged = has_unmerged or bool(overlay_objects)
            component = self._add_group(
                component, overlay_objects, label=overlay._plot.name, position=position
            )
        widget_objects = [
            widget_object
            for widget in getattr(self, kind).values()
            for widget_object in widget.get_panel_objects()
        ]
        label = self._plot.name if has_unmerged else ""
        return self._add_group(
            component, widget_objects, label=label, position=position
        )

    def _attach_reactive_widgets(self, component: Component) -> Component:
        """Attach reactive widgets at the top.

        If an overlay has the exact same reactive params (names AND values),
        one set of widgets controls both plots. Otherwise the overlay's widgets
        are shown separately with a label and their own binding.
        """
        merged = [
            overlay
            for overlay in self._overlays
            if overlay._reactive_params
            and overlay._reactive_params == self._reactive_params
        ]
        unmerged = [
            overlay
            for overlay in self._overlays
            if overlay.reactive_widgets and overlay not in merged
        ]
        if self.reactive_widgets:
            self._bind_reactive_widgets(merged)
            component = self._add_group(
                component,
                list(self.reactive_widgets.values()),
                label=self._plot.name if unmerged else "",
                position="top",
            )
        for overlay in unmerged:
            overlay._bind_reactive_widgets()
            component = self._add_group(
                component,
                list(overlay.reactive_widgets.values()),
                label=overlay._plot.name,
                position="top",
            )
        return component

    def _fetch_reactive_data(self, values: dict[str, Any]) -> nw.DataFrame[Any]:
        """Re-fetch the plot's data using the callback with the values of the reactive widgets.

        Returns:
            the data to show, i.e. the new data within the period selected in the widgets.
        """
        assert self._reactive_callback is not None, "callback is not set"
        df = self._plot._standardize_df(self._reactive_callback(**values))
        self._plot._update_df(df)
        for widget in self.widgets.values():
            df = widget.replace_df(df)
        return df

    def _bind_reactive_widgets(self, merged: list[Toolbox] | None = None) -> None:
        """Re-fetch data when the values of the reactive widgets change.

        Args:
            merged: overlays' toolboxes that are controlled by the same widgets
        """

        def on_change(*events: Any) -> None:
            values = {
                name: widget.value for name, widget in self.reactive_widgets.items()
            }
            df = self._fetch_reactive_data(values)
            # update overlays' data BEFORE updating the pane so that the re-render picks them up
            for overlay in merged or []:
                overlay._plot._update_df(overlay._fetch_reactive_data(values))
            self._plot._update_pane(df)

        for widget in self.reactive_widgets.values():
            _ = widget.param.watch(on_change, "value")
