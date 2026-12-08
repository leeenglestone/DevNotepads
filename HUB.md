# Local Notepad Hub

Connect a local MCP client over Streamable HTTP at `http://127.0.0.1:47183/hub/mcp`. Request `GET /notepads` on the same address to see which apps are registered. App-specific MCP routes remain available at `/notepads/<name>/mcp`.

The first participating app hosts the gateway on loopback. Other running Notepads register under their tool namespace and refresh their registration. If the host closes, another participant takes over the same address. Refresh the client's tool list after opening or closing an app. All participants must use the same port. The builds accept `SPECNOTEPAD_HUB_PORT` as an optional port override for isolated sessions.

## Start from a saved spec

1. In Spec Notepad, write the requirements, acceptance criteria and milestones. Use phase headings with bulleted deliverables that include the relevant requirement IDs. Review, dry-run and sign off the saved spec as needed. Use **Hand off → Hand off to an agent** to generate agent instructions.
2. Open Plan Notepad. In Spec choose **Hand off → Draft build plan → Send to Plan Notepad**. Review and import the draft in Plan. The import retains deliverables, turns phases into summary tasks and links deliverables in order. Adjust the dependencies, dates and owners in Plan.
3. In Spec, enable **Hand off → Local MCP sharing**. In Plan, enable **Allow authenticated MCP tools** in Integrations. Configure the MCP client with Plan’s `Mcp-Plan-Token` header. Call `plan.next_tasks` to find ready leaf tasks, then call `spec.get_requirement` with an `id` from the linked requirements. For older plans, resolve label IDs against the dictionary from `plan.get`.
4. Open the project in Test Notepad. After building the task, call `test.run` with the same absolute `projectRoot` and, if supplied, both `specName` and `version`. Review the commands in Test Notepad. Poll `test.get_run` with the returned `runId` until it finishes. A run of skipped tests alone does not count as passing. Vibe can request a run for the same open project from **Tools → Run in Test Notepad** and show its outcome from **Tools → Check Test Notepad run**.
5. Name linked tests with stable test and requirement or acceptance criterion IDs, such as `T_001_FR_001_ValidCheckout` or `T-001 AC-001 valid checkout`. In Spec use **Review → Test coverage → Refresh from Test Notepad** to get outcomes for the saved revision. If relevant tests fail, fix the code and run again. Once they pass, commit with the requirement IDs and call `plan.update_task` with the task's `id` and `percentComplete: 100`. Ask Plan for the next task. Spec’s code drift check remains available in Review.

## Other participants

| App | Tools and access |
| --- | --- |
| Agents Notepad | `agents.list` lists saved agents in the open project. The Agents tool registry can discover and use other Notepads through the same MCP URL. Start with `NOTEPAD_PLAN_TOKEN` for authenticated Plan calls. |
| SQL Notepad | `sql.query` reads up to 100 rows from a SQLite file explicitly selected by setting `SQLNOTEPAD_MCP_DATABASE` to its absolute path before launch. SQLite denies writes and attachments. |
| RPA Notepad | `rpa.list_workflows` lists saved workflows. `rpa.prepare_journey` reads a linked requirement from Spec and returns it with the selected workflow. Replay setup and approval remain in the RPA desktop app. |
| Prompts Notepad | `prompts.list` and `prompts.get` can read saved prompts when started with `PROMPTSNOTEPAD_MCP_SHARE=1`. Provider credentials and attachment contents are excluded. |
| RAG Notepad | `rag.search` returns keyword evidence from the current built index when started with `RAGNOTEPAD_MCP_SHARE=1`. The tool uses local retrieval. |

Each checkout vendors the same `Notepad.Hub` source so it builds independently. Keep those copies in sync when changing the routing or registration contract.

To add a participant, start a `LocalHub` with a stable lowercase app name and prefix each tool with that name and a dot. A peer listens on an ephemeral loopback port and sends its name and port to `POST /notepads/register` every two seconds. The gateway expires registrations after eight seconds without renewal. It combines matching tool names at `/hub/mcp` and dispatches peer calls by that prefix. It routes Plan credentials only to Plan.

## Browse live MCP tools

Open **Notepad Hub → Tools**, choose this app or another connected Notepad, then search by name or description. Expand **Inputs, outputs & annotations** for the server-advertised JSON schemas and hints. Refresh repeats MCP discovery on that app's own route. Disconnections and failed requests clear the previous tool list; switching apps cancels outdated requests. Discovery does not invoke tools, enable sharing, or change credentials. Missing descriptions, output schemas and approval metadata are not invented.

The catalogue is available in Agents, Dashboard, Plan, Prompts, RAG, RPA, Spec, SQL, Test and Vibe. Dashboard opens it from **Connections → Notepad Hub**. Command and Harness do not currently host the shared Notepad Hub/MCP server.

The Hub's Connections view checks installed versions and the public Microsoft Store catalogue when opened. **Check Store updates** repeats the check. Each app shows its registered Store package and detected local build versions separately, plus the version available in the device's Store market and the check time. **Upgrade in Microsoft Store** opens that app's listing when a detected version is older. The Store determines whether that release is offered to the device; the Hub never installs an update itself. Offline, failed or missing catalogue results are shown as unavailable, not as up to date. Dashboard has no configured Store listing. Local source and draft submissions are never used as evidence of a published release.

The connected-workflow overview is opt-in through the **Workflow** link. Spec, Agents, Plan, Vibe, Test and Dashboard open their normal workspace even when a saved workflow session exists. Background workflow and project changes update the overview without switching away from the workspace.
