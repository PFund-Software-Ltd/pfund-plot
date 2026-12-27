from __future__ import annotations

from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from panel.io.threads import StoppableThread

    from collections.abc import Callable

    from pfund_plot.typing import Component

from pfund_plot.renderers.base import BaseRenderer


class BrowserRenderer(BaseRenderer):
    def _create_servable(self, component: Component) -> Callable[[], Component]:
        """Wrap the component in a factory so periodic callbacks start inside the server's event loop.

        The factory is called on every page load, but all the pages show the same component,
        so the callbacks are started once and must keep running after the first page is closed.
        """
        for periodic_callback in self._periodic_callbacks:
            periodic_callback.session_scoped = False

        def _servable() -> Component:
            self.run_periodic_callbacks()
            return component

        return _servable

    def render(self, component: Component):
        if self.is_in_notebook_env():  # run browser mode in a notebook environment
            thread = cast(
                "StoppableThread", self.serve(component, show=True, threaded=True)
            )
            self.run_periodic_callbacks()
            return thread
        else:  # run in a python script
            # this will block the main thread
            _ = self.serve(self._create_servable(component), show=True, threaded=False)
