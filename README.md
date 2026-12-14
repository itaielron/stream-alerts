# Stream alerts

Phone notification (via ntfy) when Lucid Trading, My Funded Futures or Hyperprop is live on YouTube.

**Status:** reads each channel's /streams page. See the Actions tab for the latest runs.

## Setup
1. Add a repository secret `PERPS_STREAMS` (a long random name, used as the ntfy topic).
2. Subscribe to the same topic in the ntfy app.
3. Actions tab, run `stream-alerts` by hand with `test` on.

GitHub turns schedules off in a public repository after 60 days without commits.
