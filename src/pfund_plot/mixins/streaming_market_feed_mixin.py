# pyright: reportArgumentType=false, reportOptionalMemberAccess=false, reportOptionalSubscript=false, reportCallIssue=false, reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false, reportAttributeAccessIssue=false
from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

if TYPE_CHECKING:
    from pfeed.market.requests import MarketFeedStreamRequest
    from pfund_blocks.datas.bar_data import Bar
    from pfund_blocks.datas.tick_data import Tick
    from pfund_blocks.typing import Message

    from pfund_plot.plots.plot import MessageKey

import narwhals as nw
from pfund_kit.style import RichColor, TextStyle, cprint


class StreamingMarketFeedMixin:
    def _is_streaming_ready(self) -> bool:
        """Return True if all streaming dataframes have at least 2 rows (needed for e.g. ohlc to compute candle width)."""
        if not self._streaming_dfs:
            return False
        return all(df.shape[0] >= 2 for df in self._streaming_dfs.values())

    def _start_streaming(self):
        from pfund_plot.utils import import_hvplot_df_module

        # streaming always uses polars internally (see _create_streaming_row)
        import_hvplot_df_module("polars")

        requests = cast("list[MarketFeedStreamRequest]", self._feed._requests)
        for request in requests:
            resolution = request.target_resolution
            if resolution.is_bar():
                if self._y is not None:
                    assert self._y in ["open", "high", "low", "close", "volume"], (
                        "y must be 'open', 'high', 'low', 'close', or 'volume' when streaming bar data"
                    )
            elif resolution.is_tick():
                if self._y is not None:
                    assert self._y in ["price", "volume"], (
                        "y must be 'price' or 'volume' when streaming tick data"
                    )
            else:
                raise ValueError(f"Unsupported resolution: {resolution}")

        super()._start_streaming()

    def _create_streaming_row(self, data_point: Bar | Tick) -> nw.DataFrame[Any]:
        import polars as pl
        from pfund_blocks.datas.bar_data import Bar
        from pfund_blocks.datas.tick_data import Tick

        if isinstance(data_point, Tick):
            return nw.from_native(
                pl.DataFrame(
                    {
                        # ts is int64 ns since epoch; from_epoch yields a tz-naive
                        # (already UTC) datetime[ns], preserving nanosecond precision
                        "date": pl.from_epoch(
                            pl.Series([data_point.ts]), time_unit="ns"
                        ),
                        "price": [data_point.price],
                        "volume": [data_point.volume],
                    }
                )
            )
        elif isinstance(data_point, Bar):
            return nw.from_native(
                pl.DataFrame(
                    {
                        # start_ts is int64 ns since epoch (start of bar);
                        # from_epoch yields a tz-naive (already UTC) datetime[ns]
                        "date": pl.from_epoch(
                            pl.Series([data_point.start_ts]), time_unit="ns"
                        ),
                        "open": [data_point.open],
                        "high": [data_point.high],
                        "low": [data_point.low],
                        "close": [data_point.close],
                        "volume": [data_point.volume],
                    }
                )
            )
        else:
            raise ValueError(f"Unsupported streaming data type: {type(data_point)}")

    def _create_streaming_df(
        self, msg_key: MessageKey, data_point: Bar | Tick
    ) -> nw.DataFrame[Any]:
        from pfund_blocks.datas.bar_data import Bar

        is_bar = isinstance(data_point, Bar)
        new_row = self._create_streaming_row(data_point)

        if msg_key not in self._streaming_dfs:
            import datetime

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
                f"Prepending dummy row for {msg_key} to ensure at least 2 data points for the {self._class_name}\n"
                + "i.e. The first data point is dummy data",
                style=TextStyle.BOLD + RichColor.YELLOW,
            )
            df = nw.concat([dummy, new_row])
        else:
            # update the streaming dataframe
            existing_df = self._streaming_dfs[msg_key]
            last_date = existing_df["date"][-1]
            new_date = new_row["date"][0]
            if new_date == last_date:
                # same bar — replace last row
                if is_bar:
                    df = nw.concat([existing_df.head(-1), new_row])
                # NOTE: tick data could have the same timestamp!
                else:
                    df = nw.concat([existing_df, new_row])
            elif new_date > last_date:
                df = nw.concat([existing_df, new_row])
            else:
                raise ValueError(
                    f"New date {new_date} is before last date {last_date}, something is wrong with the streaming data"
                )
        return df

    def _create_msg_key(self, msg: Message) -> MessageKey:
        """Create a message key for streaming"""
        msg_key = cast("MessageKey", (msg["product"], msg["resolution"]))
        # set the first product as active by default
        if self._active_msg_key is None:
            self._active_msg_key = msg_key
        return msg_key

    # NOTE: this is added to streaming feed as a user transformation, so it must return the message
    def _on_streaming_callback(self, msg: Message) -> Message:
        from pfund_blocks.datas.bar_data import Bar

        # NOTE: a message can hold several data points, or None if there is nothing new, e.g. after resampling
        for data_point in msg["data"] or []:
            # for bar data, skip incremental updates unless incremental_update is enabled
            if (
                isinstance(data_point, Bar)
                and not self._control["incremental_update"]
                and not data_point.is_closed
            ):
                continue
            msg_key = self._create_msg_key(msg)
            df = self._create_streaming_df(msg_key, data_point)
            self._update_streaming_df(msg_key, df)

        return msg
