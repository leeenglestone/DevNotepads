# Installed versions and Microsoft Store updates

Agents, Command, Plan, Spec, Test, RAG, RPA, SQL, Prompts and Vibe Notepad display a three-part installed release version in the main-window footer. Unpackaged debug builds add `-dev`. The version tooltip shows the full Windows package version when installed and the build identifier.

Each window checks once on loading, after its native window handle exists. The asynchronous check has a 15-second timeout and is cancelled when the window closes. Only an update for the main app's package family reveals **Newer version available**. Optional content updates do not reveal the link. Clicking opens that app's Microsoft Store product page by package family name; no updates are downloaded or installed automatically.

The check uses Microsoft's supported [StoreContext update API](https://learn.microsoft.com/windows/uwp/packaging/self-install-package-updates). It reports updates offered to the current installation/account, including Store rollout and applicability rules. Offline, unavailable, timed-out and unpackaged checks leave the link hidden and describe the check status in the version tooltip. They do not claim that the app is current. Store detection requires a Store-associated package; the local portable builds cannot establish Store availability.

`StoreUpdateStatus.cs` is identical in all ten app projects. Keep the vendored copies synchronized. Windows desktop targets include Windows SDK projections; Command retains its non-Windows target when building or cross-publishing for macOS/Linux.

## Verification

- All ten desktop projects build.
- Agents UI tests cover the shared Store logic: main-package updates, optional-only updates, no update, Store failures, cancellation, timeout and unpackaged startup. They also render the footer with the update link at compact width.
- Command headless tests cover footer version display and the hidden update link for unpackaged startup.
- Agents, Command, Prompts and RPA test suites pass. RAG's UI suite fails an existing Notepad Hub dark-theme contrast assertion; the same failure was reproduced on its unchanged HEAD in an isolated worktree.

Before a Store release, launch a Store-associated older package and verify that its footer shows the installed package version and the update link opens the correct listing. Also check an up-to-date installation and an offline startup. Local tests simulate update responses; they cannot prove a newer package is currently offered by the live Store.
