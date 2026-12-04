# Notepad status dashboard

Maintain `notepad-status.html` at this repository's root, outside the public `docs/` folder.

- After changing or reviewing app versions, Store releases, product links or shared features, run `python refresh-status.py` and review the result. Do not hand-edit generated HTML or the JSON snapshot.
- Run `python refresh-status.py --offline` only when network access is unavailable; cached Store values retain their original verification time.
- Update the generator when a version convention, product link, app list or feature check changes. The sibling repositories are the source of local version and implementation evidence.
- Never label a submitted, draft or in-certification package as a published Store version. Use public Store catalogue evidence or an explicitly verified live source, with a date.
- Feature detections describe local source, not certification or delivery in the live Store build. Do not infer full accessibility or other quality claims from a keyword.
- This dashboard is refreshed on demand and during related maintenance. Do not claim it refreshes automatically in the background.
- Maintain `partner-center-snapshot.json` from the signed-in Partner Center product overview and analytics reports. Record the verification date and retain the report's metric scope and period. Omit metrics without verified values.
- The refresh script also generates `notepad-analytics.html` at the repository root. Keep Partner Center figures in the local dashboard and outside the public `docs/` site.
- Follow [Notepad release versioning](VERSIONING.md) when preparing a release in any of the ten app repositories.
