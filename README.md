# e1547-source
Makes e1547 Downloadable in Sidestore

Add this source in SideStore:

```
https://raw.githubusercontent.com/NixerTheFox/e1547-source/main/e1547-source.json
```

## Automatic updates

`.github/workflows/update-source.yml` runs every 6 hours (and can be started by hand
from the Actions tab). It runs `scripts/update_source.py`, which reads the
[clynamic/e1547 releases](https://github.com/clynamic/e1547/releases), takes every
non-prerelease release that has an `.ipa` asset, and rewrites the app's `versions`
list (newest first) with the version, build number, date, release notes, download
URL and size. If anything changed, the workflow commits the new JSON.

Run it locally with:

```
python3 scripts/update_source.py
```
