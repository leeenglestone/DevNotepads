# Notepad release versioning

Each app releases independently. Its root `VERSION` file contains a three-part release version such as `1.4.2`.

| Change | Increment |
|---|---|
| Fixes and small improvements | Patch |
| Compatible new features | Minor and reset patch |
| Breaking changes to saved files, APIs or workflows | Major and reset minor and patch |

Use the release number in the footer, release notes and download labels. Debug builds add `-dev` to the display. Build details include the source revision when the build can determine it. Store packages use the same three components plus a zero revision, such as `1.4.2.0`. The footer tooltip shows the full package number for installed Store builds.

Before making a new Store package, check the highest published and pending package versions in Partner Center. Record the highest known prior package version in the app's `STORE-VERSION-FLOOR`, and set `VERSION` above it. Keep a higher existing floor if one was recorded for a previously distributed package. The packaging scripts reject versions at or below the recorded floor and check the file version when packaging an existing publish output. The floor is a recorded release safeguard and needs a fresh Partner Center check for each Store release.

Build the app and create the package with its usual packaging command. Use that release number in the notes and download label. Update the dashboard by running `python refresh-status.py` from this folder. The dashboard reads the planned release from `VERSION` and gets the published package version from the Store catalogue.

`Notepad.Version.props` and `Get-ReleaseVersion.ps1` are vendored in each app repository so builds work from an independent checkout. Keep the shared rules in sync. Test Notepad's Store packaging entry point is `scripts/Build-Store.ps1`.
