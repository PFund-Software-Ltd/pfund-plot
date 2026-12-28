# Configuration

`pfund-plot` creates a config file at `~/.pfund_plot/config/` on first use.

## View Config

```python
import pfund_plot as plt

config = plt.get_config()
```

Or from the command line:
```bash
plt config list   # print the config and the config file's path
plt config where  # print the config directory
```

```{note} Can I change the config directory?
:class: dropdown
No, the config directory (`~/.pfund_plot/config/`) is fixed, since `pfund-plot` needs it to find the config file.
```

---

## Change Config

### In Python

Call `plt.configure()` **before** plotting. Only the options you pass are changed:
```python
plt.configure(theme="dark", design="bootstrap")
```

Changes apply to the current session only. Pass `persist=True` to also save them to the config file.

| Option | Default | Description |
| --- | --- | --- |
| `theme` | `"default"` | `"default"` (light) or `"dark"` |
| `design` | `"material-ui"` | look of the widgets: `"material-ui"`, `"material"`, `"bootstrap"`, `"fast"` or `"native"` |
| `disable_widgets` | `False` | whether to hide the widgets (e.g. the datetime range slider) in all plots |

### From the Command Line

Open the config file in your editor:
```bash
plt config open --config-file
```

To restore the defaults:
```bash
plt config reset --config-file
```
