# pyright: reportUnknownMemberType=false, reportGeneralTypeIssues=false, reportUnusedParameter=false, reportUnknownVariableType=false, reportArgumentType=false, reportUnknownArgumentType=false, reportAttributeAccessIssue=false
from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, cast

if TYPE_CHECKING:
    from collections.abc import Callable

    from param.parameterized import Event

import datetime

import narwhals as nw
import panel as pn

from pfund_plot.utils import convert_to_datetime
from pfund_plot.widgets.base import BaseWidget


def round_date(dt: datetime.datetime, to: str = "floor") -> datetime.datetime:
    """Round a datetime to the nearest second boundary.

    When a user drags the DatetimeRangeSlider, Bokeh snaps BOTH slider handles
    to the nearest step boundary (e.g. every 5000ms). This snapping truncates
    sub-second precision, producing a value like 04:55:19.000 even if the original
    datetime was 04:55:19.732. When that snapped value is synced back to the
    DatetimeRangeInput, Panel validates it against the input's start/end bounds.
    If the bound still has the original sub-second precision (04:55:19.732),
    the snapped value (04:55:19.000) falls outside the bound and validation fails.

    To prevent this, we round the bounds: floor the start date and ceil the end date,
    so the bounds are always wider than any value the slider step quantization can produce.

    Args:
        dt: the datetime to round
        to: 'floor' to round down (strip microseconds), 'ceil' to round up (next whole second)
    """
    if to == "floor":
        return dt.replace(microsecond=0)
    elif to == "ceil":
        return dt.replace(microsecond=0) + datetime.timedelta(seconds=1)
    else:
        raise ValueError(f"Invalid rounding direction: {to}, must be 'floor' or 'ceil'")


class DatetimeRangeWidget(BaseWidget):
    REQUIRED_COLS: ClassVar[list[str] | None] = ["date"]

    def __init__(
        self,
        df: nw.DataFrame[Any],
        control: dict[str, Any],
        update_callback: Callable[[nw.DataFrame[Any]], None],
    ):
        super().__init__(df, control, update_callback)
        start_date, end_date, data_shown_start_date = self._derive_dates()
        self._datetime_range_input = pn.widgets.DatetimeRangeInput(
            name="Datetime Range Input",
            start=start_date,
            end=end_date,
            value=(data_shown_start_date, end_date),
            width=150,
        )
        self._input_watcher = self._datetime_range_input.param.watch(
            self._update_datetime_range_input, "value"
        )
        self._datetime_range_slider = pn.widgets.DatetimeRangeSlider(
            name="Period",
            start=start_date,
            end=end_date,
            value=(data_shown_start_date, end_date),
            step=control["slider_step"] or self._derive_slider_step(),
        )
        self._slider_watcher = self._datetime_range_slider.param.watch(
            self._update_datetime_range_slider, "value"
        )
        # self._max_data = pn.rx(df.shape[0])
        # self._data_slider = pn.widgets.IntSlider(
        #     name='Number of Most Recent Data Points',
        #     value=num_data_shown,
        #     start=control['num_data'],
        #     end=self._max_data,
        #     step=control['slider_step']
        # )
        # self._data_slider.param.watch(self._update_data_slider, 'value')
        # self._show_all_button = pn.widgets.Button(name='Show All', button_type='primary')
        # self._show_all_button.on_click(self._max_out_data_slider)

    @property
    def datetime_range_input(self) -> pn.widgets.DatetimeRangeInput:
        return self._datetime_range_input

    @property
    def datetime_range_slider(self) -> pn.widgets.DatetimeRangeSlider:
        return self._datetime_range_slider

    @property
    def selected_period(self) -> tuple[datetime.datetime, datetime.datetime]:
        start_date, end_date = self._datetime_range_slider.value
        return convert_to_datetime(start_date), convert_to_datetime(end_date)

    def get_panel_objects(self) -> list[pn.widgets.Widget]:
        return [self._datetime_range_input, self._datetime_range_slider]

    @staticmethod
    def _filter_df(
        df: nw.DataFrame[Any],
        start_date: datetime.datetime,
        end_date: datetime.datetime,
    ) -> nw.DataFrame[Any]:
        return df.filter((nw.col("date") >= start_date) & (nw.col("date") <= end_date))

    def _fan_out_to_overlays(
        self, start_date: datetime.datetime, end_date: datetime.datetime
    ) -> None:
        """Filter each overlay widget's full df by the same date range and trigger its update.
        Must be called BEFORE the parent's _update_callback so the DynamicMap re-render
        picks up the updated overlay dfs.
        """
        for overlay_widget in self._overlays:
            filtered = self._filter_df(overlay_widget._df, start_date, end_date)
            overlay_widget._update_callback(filtered)

    def _derive_dates(
        self,
    ) -> tuple[datetime.datetime, datetime.datetime, datetime.datetime]:
        """Return the start and end date of the df, and the start date of the data shown by default."""
        date_col = self._df["date"]
        num_data_shown = date_col.len()
        if self._control.get("num_data") is not None:
            num_data_shown = min(self._control["num_data"], num_data_shown)
        return (
            round_date(convert_to_datetime(date_col[0]), to="floor"),
            round_date(convert_to_datetime(date_col[-1]), to="ceil"),
            round_date(convert_to_datetime(date_col[-num_data_shown]), to="floor"),
        )

    def _derive_slider_step(self) -> int:
        date_col = self._df["date"]
        if date_col.len() < 2:
            # can't infer resolution from a single row, use 1 second,
            # which is the full range of the slider in this case, see round_date()
            return 1000
        # infer resolution from data
        resolution_ms = (date_col[1] - date_col[0]).total_seconds() * 1000
        # use 5x resolution as step, so user can move meaningfully but not too coarsely
        slider_step = int(resolution_ms * 5)
        return slider_step

    def _update_datetime_range_input(self, event: Event):
        start_date, end_date = self._datetime_range_input.value
        # silently update the _datetime_range_slider as well, temporarily remove the watcher
        self._datetime_range_slider.param.unwatch(self._slider_watcher)
        try:
            _ = self._datetime_range_slider.param.update(value=(start_date, end_date))
        finally:
            self._slider_watcher = self._datetime_range_slider.param.watch(
                self._update_datetime_range_slider, "value"
            )
        # update overlay dfs BEFORE parent re-render so DynamicMap picks them up
        self._fan_out_to_overlays(start_date, end_date)
        df_filtered = self._filter_df(self._df, start_date, end_date)
        self._update_callback(df_filtered)

    def _update_datetime_range_slider(self, event: Event):
        start_date, end_date = self._datetime_range_slider.value
        # silently update the _datetime_range_input as well, temporarily remove the watcher
        self._datetime_range_input.param.unwatch(self._input_watcher)
        try:
            _ = self._datetime_range_input.param.update(value=(start_date, end_date))
        finally:
            self._input_watcher = self._datetime_range_input.param.watch(
                self._update_datetime_range_input, "value"
            )
        # update overlay dfs BEFORE parent re-render so DynamicMap picks them up
        self._fan_out_to_overlays(start_date, end_date)
        df_filtered = self._filter_df(self._df, start_date, end_date)
        self._update_callback(df_filtered)

    def update_df(self, df: nw.DataFrame[Any]):
        """Update widget bounds and df reference for new df (currently only used when receiving streaming data)."""
        self._df = df
        if self._df.shape[0] < 2:
            raise ValueError("df must have at least 2 rows")
        date_col = df["date"]
        new_end = round_date(convert_to_datetime(date_col[-1]), to="ceil")

        self._datetime_range_input.param.unwatch(self._input_watcher)
        self._datetime_range_slider.param.unwatch(self._slider_watcher)
        try:
            # check if slider was at the end before updating
            # NOTE: strip tzinfo before comparing because Panel/Bokeh may return
            # tz-aware datetimes from .value after user interaction
            slider_start, slider_end = self._datetime_range_slider.value

            was_at_end = convert_to_datetime(slider_end) >= convert_to_datetime(
                self._datetime_range_slider.end
            )

            # expand bounds
            self._datetime_range_slider.end = new_end
            self._datetime_range_input.end = new_end

            # auto-extend value to include new data if slider was at the end
            if was_at_end:
                _ = self._datetime_range_slider.param.update(
                    value=(slider_start, new_end)
                )
                _ = self._datetime_range_input.param.update(
                    value=(slider_start, new_end)
                )
        finally:
            self._input_watcher = self._datetime_range_input.param.watch(
                self._update_datetime_range_input, "value"
            )
            self._slider_watcher = self._datetime_range_slider.param.watch(
                self._update_datetime_range_slider, "value"
            )

    def replace_df(self, df: nw.DataFrame[Any]) -> nw.DataFrame[Any]:
        """Switch to a completely new df and keep the selected period if possible.

        If (almost) nothing in the new df is in the selected period, e.g. when switching
        from minute to daily data, go back to the period shown by default.
        """
        self._df = df
        if self._parent is not None:
            # the period is selected in the parent plot's widget
            return self._filter_df(
                df, *cast("DatetimeRangeWidget", self._parent).selected_period
            )
        if df.shape[0] == 0:
            return df

        slider = self._datetime_range_slider
        period = self.selected_period
        start_date, end_date, default_start_date = self._derive_dates()
        # an end of the slider that wasn't moved by the user follows the new data
        selected_start = (
            start_date
            if period[0] <= convert_to_datetime(slider.start)
            else max(period[0], start_date)
        )
        selected_end = (
            end_date
            if period[1] >= convert_to_datetime(slider.end)
            else min(period[1], end_date)
        )
        df_filtered = self._filter_df(df, selected_start, selected_end)
        if df_filtered.shape[0] < 2:
            selected_start, selected_end = default_start_date, end_date
            df_filtered = self._filter_df(df, selected_start, selected_end)

        # silently update the widgets, temporarily remove the watchers
        self._datetime_range_input.param.unwatch(self._input_watcher)
        slider.param.unwatch(self._slider_watcher)
        try:
            new_period = {
                "start": start_date,
                "end": end_date,
                "value": (selected_start, selected_end),
            }
            _ = self._datetime_range_input.param.update(**new_period)
            _ = slider.param.update(
                **new_period,
                step=self._control["slider_step"] or self._derive_slider_step(),
            )
        finally:
            self._input_watcher = self._datetime_range_input.param.watch(
                self._update_datetime_range_input, "value"
            )
            self._slider_watcher = slider.param.watch(
                self._update_datetime_range_slider, "value"
            )
        if self.selected_period != period:
            self._fan_out_to_overlays(selected_start, selected_end)
        return df_filtered

    # @property
    # def data_slider(self) -> pn.widgets.IntSlider:
    #     return self._data_slider

    # @property
    # def show_all_button(self) -> pn.widgets.Button:
    #     return self._show_all_button

    # def _update_data_slider(self, event: Event):
    #     self._update_callback(self._df.tail(self._data_slider.value))

    # def _max_out_data_slider(self, event: Event):
    #     self._data_slider.value = self._max_data.rx.value
