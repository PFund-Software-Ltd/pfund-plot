# CLI Commands

| Command | Description |
| --- | --- |
| [`plt serve`](#plt-serve) | Serve a chart or layout as a web app |
| [`plt config`](#plt-config) | View and change the configuration |
| `plt tui` | Open the terminal UI |

Run `plt <command> --help` for the full details of any command.

---

(plt-serve)=
## `plt serve`

```text
plt serve FILE [OPTIONS]
```

Same as [`panel serve`](https://panel.holoviz.org/how_to/server/commandline.html): all options are passed to it. The most useful ones:

| Option | Description | Default |
| --- | --- | --- |
| `--show` | Open the app in the browser | |
| `--dev` | Reload the app when the file changes | |
| `--port` | Port to listen on | `5006` |

Call `.servable()` on the plot instead of `.show()`:

```python
# app.py
import pandas as pd
import pfund_plot as plt

df = pd.DataFrame({
    "date": pd.date_range("2025-01-01", periods=5),
    "price": [1, 2, 3, 2, 4],
})
plt.line(df, x="date", y="price").servable()
```

```bash
plt serve app.py --show --dev
```

```{tip}
Install `watchfiles` for a better `--dev` experience: `pip install watchfiles`. Panel uses it to detect file changes, and shows a warning without it.
```

---

(plt-config)=
## `plt config`

| Command | Description |
| --- | --- |
| `list` | Print the config and the config file's path |
| `where` | Print the config directory |
| `set` | Change the data path (`--data`), log path (`--log`) or cache path (`--cache`) |
| `open` | Open the config file (`-c`) in your editor |
| `reset` | Reset the config file (`-c`) to defaults |

See [Configuration](config.md) for details.

---

## `pfund-shell`

`pfund-plot` comes with `pfund-shell`, an interactive shell that brings together the commands of every installed package in the PFund ecosystem (e.g. `pfund-plot`, `pfeed`) in one place, with autocompletion:

```bash
pfund-shell
```
