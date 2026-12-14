# GodsEye (LUX) - TV Series Favouriteness Rating & Multi-Tier Recognition Record

## 1. TV Series Recognition Engine
- **Location**: `masterlib.py` (`tv_series_index`) and `MovieHQ_GUI.py` (`tv_series_index`, `load_tv_hub`)
- **Execution Tiers**:
  1. Standard/Legacy Regex: `S01E01`, `S1E5`, `S01.E05`
  2. Alternative Syntax Regex: `1x05`, `01x05`, `02x105`
  3. Written Word Regex: `Season 1 Episode 5`, `Season 01 Ep 05`
  4. Episode Only Regex: `EP05`, `Episode 12`
  5. Parent Folder Parsing Fallback: Extracts show title from folder structure (`Downloads/ShowName/Season 1/01.mkv`).

## 2. TV Series Favouriteness Rating Slider System
- **Bookmark Button Removed**: The star bookmark button has been removed from TV Series cards and list rows. Rating sliders are now the sole measure of favouriteness.
- **Persistence Storage**: `Vault/tv_ratings.json` (maps `series_name` -> `int` rating scale `0-10`).
- **UI Components**:
  - Interactive `QSlider` (range 0 to 10) integrated into both Grid Cards (`_create_tv_grid_card`) and List Rows (`_create_tv_list_row`).
  - Dynamic `⭐ Rating/10` display badge that updates live during drag.
- **Real-Time Sorting**:
  - Dragging or adjusting any slider triggers a smooth 50ms debounced real-time re-sort (`_tv_rating_sort_timer`). Cards instantly re-order dynamically as ratings change.
  - "Highest Rated" is the top default sorting mode (`self._tv_sort_mode = 0`).
  - Sort tuple key: `(get_rating(series), last_watched_index)` descending.
