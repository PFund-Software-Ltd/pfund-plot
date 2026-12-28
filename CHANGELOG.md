## [0.0.8](https://github.com/PFund-Software-Ltd/pfund-plot/compare/v0.0.7...v0.0.8) - 2026-12-28

### 🐛 Bug Fixes

- *(streaming)* Start a feed shared by several plots only once

### 📚 Documentation

- Add concepts, backend and widgets pages, and expand the rest

### 🧪 Testing

- Add an import time budget test

## [0.0.7](https://github.com/PFund-Software-Ltd/pfund-plot/compare/v0.0.6...v0.0.7) - 2026-12-28

### 🐛 Bug Fixes

- Keep the theme, design and extensions on every page of plt serve
- Title plt.marker "Marker" instead of "Scatter"
- Stop cutting off the price axis of the svelte candlestick

### 📚 Documentation

- Update website notebook to pfund-plot 0.0.6 and latest dependencies
- Write the documentation
- Remove the placeholder pages added by the dev server

### 💼 Other

- *(bump)* Pfund-kit 0.1.28

## [0.0.6](https://github.com/PFund-Software-Ltd/pfund-plot/compare/v0.0.5...v0.0.6) - 2026-12-28

### 🚀 Features

- Apply class-level style and control to new plots
- Svelte candlestick follows the dark theme
- Draw markers beside candles with optional text
- Use Panel's Material UI design by default

### 🐛 Bug Fixes

- Add back pfund-kit in dependencies after removing pfeed from it
- Chained settings, streaming layouts, single-row plots and area chart updates
- Svelte charts in marimo, dark mode, theme config and overlapping plots
- Reloading streaming pages and keeping the period after a reactive change
- Svelte candlestick fits all candles on first load
- Importing pfund_plot breaks other widgets in marimo
- *(layout)* Stop plots from being cut off in plt.layout

### 📚 Documentation

- Add README.py
- Update README.py
- Link X badge to the follow prompt
- Remove cacheSeconds from PyPI badges
- Update README badges
- Describe pfund-plot as a meta-plotting library
- Shorten the package description

### 🚜 Refactor

- Remove pfeed from dependencies
- Import Resolution and ProductName types from pfund_blocks
- Migrate to pfeed 0.0.27
- Split BasePlot into toolbox, stream and canvas
- Remove unused DataFrameBackend and perspective backend
- *(js-tap)* Replace deprecated svelte class directives
- Fix ruff and ty errors

### ⚙️ Miscellaneous Tasks

- Re-init afterpython tooling, add ty config, root justfile and link-venv script
- Remove docs_OLD and update ruff config

### 💼 Other

- Update pixi.lock after version bump
- *(deps)* Bump dependencies, drop python 3.12, add 3.15 and uv.lock
- *(deps)* Update pixi.lock and uv.lock
- *(js-tap)* Migrate to vite+ and bump pnpm to 12
- Re-init afterpython with 0.5.6
- Update uv.lock
- Ship py.typed so type checkers use the package's type hints

## [0.0.5](https://github.com/PFund-Software-Ltd/pfund-plot/compare/v0.0.4...v0.0.5) - 2026-06-05

### 🚀 Features

- Add plt.panel for wrapping e.g. LazyRow

### 💼 Other

- Update pixi.lock after version bump
- Version 0.0.4 → 0.0.5

## [0.0.4](https://github.com/PFund-Software-Ltd/pfund-plot/compare/v0.0.3...v0.0.4) - 2026-06-05

### 🐛 Bug Fixes

- Should not apply widget-based data trimming (e.g. datetime widget's num_data) unconditinoally even when .control(widgets=False)

### 💼 Other

- Update pixi.lock after version bump
- Version 0.0.3 → 0.0.4

## [0.0.3](https://github.com/PFund-Software-Ltd/pfund-plot/compare/v0.0.2...v0.0.3) - 2026-06-05

### 🐛 Bug Fixes

- Js bundle point to the right path after using src/ project structure

### 💼 Other

- Update pixi.lock after version bump
- Version 0.0.2 → 0.0.3

## [0.0.2](https://github.com/PFund-Software-Ltd/pfund-plot/compare/v0.0.1...v0.0.2) - 2026-06-05

### 🐛 Bug Fixes

- Remove static_dirs

### 🚜 Refactor

- Use src/ project structure
- Use src/ project structure

### ⚙️ Miscellaneous Tasks

- Update pixi lock

### 💼 Other

- Version 0.0.1 → 0.0.2

## [0.0.1] - 2026-06-05

### 🚀 Features

- Support plotting streaming data in candlestick
- Add line chart (bokeh backend)

### 🐛 Bug Fixes

- Make rendering work in marimo notebook when streaming=False
- Avoid recreating objects in candlestick_plot and rendering bug after updating to panel 1.7
- Anywidget and ipywidgets-bokeh js incompatibility issue
- Missing _create_plot() in layout and tabs
- Update layout and tabs to support streaming

### 📚 Documentation

- Update README
- Add gif to README
- Update README
- Init afterpython

### 🚜 Refactor

- Change to OOP and support using svelte (e.g. tradingview's lightweight-charts)
- Add LazyPlot, function chaining, remove module-level singleton and clean up style and control (now exists at both class and instance level)
- Change renderer to OOP

### 🎨 Styling

- Fix linting issue

### ⚙️ Miscellaneous Tasks

- Bump to 0.0.1.dev3
- Update pyproject
- Update github workflows to bundle js code
- Fix pixi lock, use frozen: true

### 💼 Other

- Version 0.0.1.dev3 → 0.0.1
- Update pixi.lock after version bump
- Revert version back to 0.0.1.dev3 in pyproject
- Version 0.0.1.dev3 → 0.0.1
