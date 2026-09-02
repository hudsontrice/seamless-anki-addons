# Review Calendar — Simply Anki

`show_on_deck_browser`
: Show the calendar on the main deck list.

`show_on_overview`
: Show the calendar on the deck overview (current deck only).

`show_stats`
: Show streak and average stats under the grid. Default off.

`show_months`
: Show month labels above the grid. Default off.

`show_weekdays`
: Show weekday labels beside the grid. Default off.

`alternate_months`
: Tint empty days with alternating month backgrounds. Default off.

`show_simulate_target`
: Mark the current deck’s Deck Progress Simulate target on the calendar and extend the window so that day is visible. Default off.

`color_theme`
: Heatmap palette for completed reviews: `blue` (default), `green`, `teal`, `orange`, `rose`, or `purple`.

`due_theme`
: Heatmap palette for upcoming due days after today. Same options as `color_theme`; default `orange`.

`range_mode`
: `rolling` centers today in the window (default). `year` shows the calendar year.

`open_browser_on_click`
: Open Browse for cards reviewed on a clicked day.

`exclude_reschedules`
: Ignore FSRS/manual reschedule revlog entries (Review Heatmap default).

`history_days`
: Window length for rolling mode (default 365). Ignored for year mode.

`forecast_days`
: Legacy forward-days hint; rolling and year modes set their own forward extent.

`week_start`
: First weekday, 0=Sunday … 6=Saturday. Default Monday.

Days use Anki’s `day_cutoff`, matching Stats → Calendar.
