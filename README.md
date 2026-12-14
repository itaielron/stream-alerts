# Stream alerts

Phone notification (via ntfy) when Lucid Trading, My Funded Futures or Hyperprop is live on YouTube.

**Status:** logic tested with fake pages only. Not yet run on GitHub or against real YouTube from there.

## Setup
1. Add a repository secret `NTFY_TOPIC` (a long random name).
2. Subscribe to the same topic in the ntfy app.
3. Actions tab, run `stream-alerts` by hand with `test` on.

GitHub turns schedules off in a public repository after 60 days without commits.
