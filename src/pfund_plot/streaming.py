# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false, reportPrivateUsage=false
from __future__ import annotations

from typing import TYPE_CHECKING, Any, TypeIs, cast

if TYPE_CHECKING:
    from pfeed.base.feed import BaseFeed
    from pfeed.market.feed import MarketFeed
    from pfeed.market.requests import MarketFeedStreamRequest
    from pfund_blocks.datas.bar_data import Bar
    from pfund_blocks.datas.tick_data import Tick
    from pfund_blocks.typing import Message

    from pfund_plot.plots.plot import BasePlot
    from pfund_plot.typing import MessageKey, StreamingDfs

import asyncio
import datetime
from copy import deepcopy
from threading import Thread

import narwhals as nw
from pfund_kit.style import RichColor, TextStyle, cprint


def is_feed(data: object) -> TypeIs[BaseFeed]:
    """Whether the data is a pfeed's feed object."""
    try:
        from pfeed.base.feed import BaseFeed
    except ImportError:
        # pfeed is optional (streaming only); without it data can't be a feed
        return False
    return isinstance(data, BaseFeed)


class MarketFeedStream:
    """The live data of one plot: runs the feed, turns its messages into dataframes and refreshes the plot.

    How data flows:
        feed -> _on_message() -> dfs (one dataframe per product and resolution)
        -> the active one becomes the plot's dataframe -> refresh_ui() draws it periodically
    """

    def __init__(self, plot: BasePlot, feed: MarketFeed):
        from pfeed.market.feed import MarketFeed
        from pfeed.streaming.mixin import StreamingMixin

        if not isinstance(feed, MarketFeed):
            raise ValueError(f"Unsupported feed type for streaming: {type(feed)}")
        if not isinstance(feed, StreamingMixin):
            raise ValueError(
                "feed must be a pfeed's Feed object that supports streaming"
            )
        # set pipeline mode to True for streaming to standardize the run method to be feed.run()
        assert feed.is_pipeline(), f"{feed} must be in pipeline mode"
        assert feed._num_workers is None, (
            f"Ray is not supported in streaming plot, {feed.__class__.__name__} 'num_workers' must be None"
        )
        self._plot = plot
        self.feed: MarketFeed = feed
        self.dfs: StreamingDfs = {}
        self.active_key: MessageKey | None = None
        self.thread: Thread | None = None
        self._task: asyncio.Task[Any] | None = None

    def __deepcopy__(self, memo: dict[int, Any]) -> MarketFeedStream:
        new = object.__new__(type(self))
        memo[id(self)] = new
        for k, v in self.__dict__.items():
            setattr(new, k, deepcopy(v, memo))
        self._restore_copied_feed(new.feed, self.feed, memo)
        return new

    @staticmethod
    def _restore_copied_feed(
        copied_feed: MarketFeed, original_feed: MarketFeed, memo: dict[int, Any]
    ) -> None:
        """Restore what is lost or still shared after deepcopying a pfeed's streaming feed, so that the copy streams on its own."""
        for (request, dataflows), original_dataflows in zip(
            copied_feed._dataflows.items(),
            original_feed._dataflows.values(),
            strict=True,
        ):
            for dataflow, original_dataflow in zip(
                dataflows, original_dataflows, strict=True
            ):
                # pfeed drops the faucet when copying a streaming dataflow, see DataFlow.__getstate__()
                dataflow._faucet = deepcopy(original_dataflow._faucet, memo)
                # deepcopy doesn't copy functions, so the resampler in their closures is still the original's,
                # sharing it counts the volume twice when both feeds are streaming
                dataflow._default_transformations = (
                    copied_feed._get_default_transformations(request)
                )

    def connect(self) -> None:
        """Connect the plot to the feed, must be called before the feed runs."""
        from pfund_plot.utils import import_hvplot_df_module

        plot = self._plot
        for request in cast("list[MarketFeedStreamRequest]", self.feed._requests):
            plot._check_streaming_request(request)
        assert self.feed.is_streaming(), (
            "No streaming request in the feed, call feed.stream() or feed.replay() first"
        )

        # streaming always uses polars internally (see _create_row)
        import_hvplot_df_module("polars")
        plot._add_periodic_callback(self.refresh_ui)
        for dataflow in self.feed.dataflows:
            dataflow.add_user_transformations([self._on_message])

    def run(self) -> None:
        """Run the feed in the background, call it once per feed, since plots can share the same one."""
        if not self.feed.is_running():
            if not self._plot.is_in_notebook_mode():
                self.thread = Thread(target=self.feed.run, daemon=True)
                self.thread.start()
            else:
                self._task = asyncio.get_running_loop().create_task(
                    self.feed.run_async()
                )

    def is_ready(self) -> bool:
        """Return True if all dataframes have at least 2 rows (needed for e.g. ohlc to compute candle width)."""
        return bool(self.dfs) and all(df.shape[0] >= 2 for df in self.dfs.values())

    def refresh_ui(self) -> None:
        """Update pane and widgets using the newest data (updated in _on_message)"""
        plot = self._plot
        if plot._df is not None and self.is_ready():
            plot._update_pane(plot._df)
            plot._toolbox.update(plot._df)

    def set_active_key(self, msg_key: MessageKey) -> None:
        """Switch which streaming product is displayed."""
        self.active_key = msg_key
        if msg_key in self.dfs:
            df = self.dfs[msg_key]
            self._plot._update_df(df)
            self._plot._update_pane(df)
            # Update other widgets (e.g. datetime range) for the new product's data
            for widget in self._plot._toolbox.widgets.values():
                widget.update_df(df)

    # NOTE: this is added to streaming feed as a user transformation, so it must return the message
    def _on_message(self, msg: Message) -> Message:
        from pfund_blocks.datas.bar_data import Bar

        # NOTE: a message can hold several data points, or None if there is nothing new, e.g. after resampling
        control = self._plot._control
        assert control is not None, "control is not set"
        for data_point in msg["data"] or []:
            # for bar data, skip incremental updates unless incremental_update is enabled
            if (
                isinstance(data_point, Bar)
                and not control["incremental_update"]
                and not data_point.is_closed
            ):
                continue
            msg_key = cast("MessageKey", (msg["product"], msg["resolution"]))
            # set the first product as active by default
            if self.active_key is None:
                self.active_key = msg_key
            self._update_df(msg_key, data_point)
        return msg

    def _update_df(self, msg_key: MessageKey, data_point: Bar | Tick) -> None:
        df = self._append_row(msg_key, data_point)
        # if exceeds max_data, truncate the dataframe
        assert self._plot._control is not None, "control is not set"
        max_data = self._plot._control["max_data"]
        if max_data and df.shape[0] > max_data:
            df = df.tail(max_data)
        self.dfs[msg_key] = df
        # update the plot's data if the received message key is the active key
        if msg_key == self.active_key:
            self._plot._update_df(df)

    @staticmethod
    def _create_row(data_point: Bar | Tick) -> nw.DataFrame[Any]:
        import polars as pl
        from pfund_blocks.datas.bar_data import Bar
        from pfund_blocks.datas.tick_data import Tick

        if isinstance(data_point, Tick):
            ts = data_point.ts
            cols = ["price", "volume"]
        elif isinstance(data_point, Bar):
            ts = data_point.start_ts
            cols = ["open", "high", "low", "close", "volume"]
        else:
            raise ValueError(f"Unsupported streaming data type: {type(data_point)}")
        return nw.from_native(
            pl.DataFrame(
                {
                    # ts is int64 ns since epoch; from_epoch yields a tz-naive
                    # (already UTC) datetime[ns], preserving nanosecond precision
                    "date": pl.from_epoch(pl.Series([ts]), time_unit="ns"),
                    **{col: [getattr(data_point, col)] for col in cols},
                }
            )
        )

    def _append_row(
        self, msg_key: MessageKey, data_point: Bar | Tick
    ) -> nw.DataFrame[Any]:
        """Return the message key's dataframe including the new data point."""
        from pfund_blocks.datas.bar_data import Bar

        is_bar = isinstance(data_point, Bar)
        new_row = self._create_row(data_point)

        if msg_key not in self.dfs:
            # prepend a dummy row so df starts with 2 rows,
            # needed for DatetimeRangeWidget to derive slider step from date_col[1] - date_col[0]
            # for tick data, use 1 second as the dummy interval
            resolution_seconds = data_point.resolution.to_seconds() if is_bar else 1
            dummy = new_row.with_columns(
                # cast back to ns: subtracting a timedelta downcasts datetime[ns] -> datetime[us],
                # which would then fail to concat with the ns-precision new_row below
                (nw.col("date") - datetime.timedelta(seconds=resolution_seconds)).cast(
                    nw.Datetime("ns")
                ),
            )
            cprint(
                f"Prepending dummy row for {msg_key} to ensure at least 2 data points for the {self._plot._class_name}\n"
                + "i.e. The first data point is dummy data",
                style=TextStyle.BOLD + RichColor.YELLOW,
            )
            return nw.concat([dummy, new_row])

        df = self.dfs[msg_key]
        last_date = df["date"][-1]
        new_date = new_row["date"][0]
        if new_date < last_date:
            raise ValueError(
                f"New date {new_date} is before last date {last_date}, something is wrong with the streaming data"
            )
        # same bar — replace last row
        # NOTE: tick data could have the same timestamp!
        if new_date == last_date and is_bar:
            df = df.head(-1)
        return nw.concat([df, new_row])
