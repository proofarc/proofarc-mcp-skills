# Changelog — proofarc-skills

## 0.4.3 — 2026-12-13
- `crawl-to-tests` `show <page>`: one read of the page instead of three (form, then input, then button). Each answer
  repeats the crawl's header, so on Toolshop's Hand Tools page one read is 3,456 characters against 5,829 for the three,
  and Haiku made three calls in the #1235 run. `type=` is added only when the user asks for one kind of control.
  A control on every page (the header's search form) is left out of the one read and only counted (`sharedLeftOut`)
  when the page has controls of its own; when such controls are all the page has, they are kept and marked
  (`sharedKept`). A typed read used to keep them whenever the page had nothing else of that kind; the user can still
  ask for one by its text. The one read asks for up to 500 controls (the default is 50, where the three typed reads
  had 50 each); a page with more says `truncated`, and the skill offers one kind at a time.

## 0.4.2 — 2026-12-12
- **Follows the platform's MCP changes of 12 December (#1207, #1208).**
  - `run-test` and `api-test`: `execute_api_scenario` now waits for the result and returns a summary by default, so the skills no longer poll after it (polling only when it answers `timedOut: true`). `api-test` used the old name `execute_scenario`, which cost a turn on the rename notice.
  - `crawl-to-tests` `show <page>`: a page's answer leaves out the header, menu and footer when the page has controls of its own (`sharedLeftOut`; the skill mentions it only then, and `sharedKept` means every control the search matched is a shared one, kept so the answer is not empty), and a page not in the crawl answers `nearestPages`.
  - Needs a platform from 12 December or later; an older one keeps the old answers and the skills poll there, as before.
- **From the QA run of 0.4.1 (#1216):**
  - `crawl-to-tests`: no more `config: timeout: 15000`. It replaced the platform's page-load limit too (60 s), so a page that took 32 s failed the first run, and the AI had to edit and rerun the test. The skill now leaves the wait time to the platform (30 s per wait, 60 s per page load) and sets a step's own `timeout:` only where one step needs longer. Both examples follow it.
  - `crawl-to-tests` and `run-test`: a UI run asks for `summarize=True`, and a failed run reads only its `failureReason` (`get_execution_status(..., field="failureReason")`) instead of the whole run (about 10,000 characters).
  - `run-test` and `api-test`: an API run leaves out `environment` unless the user named one. The scenario runs in its own, and the answer (platform from 12 Dec) names the environment and login used; on the default model a new session read the scenario and the whole project context (6,376 characters) first, only to find the environment.
  - `crawl-to-tests`: never crawl with `sign_in=false` (Haiku did, the crawl was not kept, and it crawled again: 8 minutes); prove a test can fail by changing the test, never a saved property (Haiku broke a property every test reads); `show <page>` tells the user about the left-out header and menu (Haiku did not).
- **Haiku now uses `api-test` on a direct API request (skills#5).** Asked "create an API test for GET …/products",
  Haiku loaded no skill, tried `curl`, guessed an application name and needed a second run; Opus loaded `api-test`.
  - `api-test`'s description lists the direct phrasings (as `crawl-to-tests` does), and a new step 0 picks the server
    and calls `get_working_context` with the address, handing to `project-setup` only for what is missing. `create-test`
    sends an API address or endpoint straight to `api-test` (it used to send any URL to `crawl-to-tests`).
  - `api-test` named three tools that no longer exist: `validate_scenario_yaml` and `create_scenario_from_yaml`
    (renamed `…_api_…` in October) and `create_scenario_from_swagger` (removed in December); each call answered
    "renamed" or "removed" and did nothing. It also shows the body-check form (`assert:` with `path` and `exists`,
    `equals`, …): Haiku guessed `jsonPath`/`notEmpty` and needed two more validations.
  - A target with no application yet: read its spec with `parse_swagger(url=<specUrl>)` (#1221).
  - **New check, `tools/check_tool_names.py`:** every tool a skill names must be in the server's tool list (made from
    the MCP server's own registry; the command is in the file). It found the three names above.
  - Rerun of the issue's Haiku request on dev with this plugin: `api-test` loaded first, no `curl`, the existing
    Toolshop API application reused, passed on the first run (21 turns, $0.013). Before: no skill, a `curl` attempt, a
    refused application name, a failed first run.

## 0.4.1 — 2026-12-02
- **Reusable flows and application properties.** The platform now keeps an application's shared steps as **flows** (`- flow: signIn`, versioned, up to three deep, with inputs) and its locators and expected text as **properties** (`{{shop.login.submit}}`). No skill knew about either, so agents copied the sign-in into every test and wrote every locator as a literal.
  - `crawl-to-tests` (new Test rule 10) and `mobile-test` read `list_flows` and `get_application_properties` once per session before drafting, call an existing flow in one line instead of copying its steps, write a property's reference instead of its literal, and validate a test that calls a flow with its `application`.
  - `create-test` passes the same rule on to the skill it hands off to.
  - **Always properties** (owner, 2026-12-03): every locator and expected text a skill writes is an application property reference, saved first when the application has none; a script several tests need is a property too. Never credentials.
  - The examples follow it: the web reference, the mobile test and the flow example save their locators and expected text as properties and use only references. `reusable-flows` says the order when a block still holds literals: properties first, the tests updated and run, then the flow built from the updated block.
  - **New check, `tools/check_examples.py`:** fails when a web or mobile example holds a literal selector or expected text, shows a property value that is not JSON, or uses a reference no shown property holds. The driver now also checks the YAML an agent validates, and `flows-reuse.json` requires `flow: openCategory` in it with no copied steps.
  - The check refuses a selector or expected text whose reference is not a shown property (a bare `{{loginButton}}` included), and any other reference that is neither a property, a built-in nor a captured value.
  - The check parses every example as YAML (any shape, inline mappings included) instead of reading lines; it needs PyYAML and markdown-it-py (`tools/requirements.txt`). It reads every field the platform treats as a locator or expected text (`selector`, `css`, `cssSelector`, `xpath`, `element`, a `locator` map, `expected`, `expectedText`, `expectedValue`), examples found by a Markdown parser (``` or ~~~ fences, labelled `yaml` or `yml` in any case, or unlabelled ones holding steps), and property calls read by Python's own parser, so each call's arguments are its own; a call whose key or value is not a plain quoted string (`json.dumps(...)`) is reported. It also reads indented code blocks and inline code spans that hold test steps. The trial reads the agent's draft the same way (`yaml_refs_only`), and accepts only property names the session read from `get_application_properties` or saved with `set_application_property` (counted only once the platform confirms the save), and compares its parsed steps with the flow's own (`yaml_forbid_steps`); a draft that reaches another page, or uses a reference whose name merely contains the flow's text, passes.
  - **New skill: `reusable-flows`.** Finds steps many tests repeat, saves them as a flow, moves one test first (exact step match, the test updated in place so it keeps its id and history, validated, run), then the rest; explains `FLOW_IN_USE` and `confirm`; saves repeated locators as properties.
  - A block whose captured value is read after it: on web the flow lists it in `outputs:`; on mobile (no outputs) such a block stays in the test.
  - Needs a platform whose `/mcp/ui` and `/mcp/mobile` carry `get_application_properties` and `set_application_property` (added 2026-12-02); on an older one they are only on `/mcp`.

## 0.4.0 — 2026-11-11
- **New skill: `mobile-start`.** A customer asked whether mobile testing is ready, what they need (APK/IPA, device farm), what it can do (Android, iOS, real devices) and whether to use MCP or the web app. The skill checks the instance first (`list_device_farm_accounts`, `list_mobile_apps`, `get_mobile_app`), then answers from one list of facts taken from the platform's code and data on 2026-11-11: Android on real BrowserStack devices is ready and in regular use; iOS is supported and little used (an `.ipa` signed for test devices, uploaded to the app in the web app like an APK); static inspection of a build is free and needs no device; Sauce Labs is built in but unproven; AWS Device Farm is refused. The recommendation: set up and upload the build in the web app (the upload is web-only), and write and run tests over MCP. It hands off to `mobile-test` or `project-setup`.
- **mobile-test: the device-farm account is not on the app any more.** The skill told the AI to put the BrowserStack username and key in the app's `cloud_config`; since #584 the platform refuses that, and an admin sets the account once under Admin → Device farm (`set_device_farm_account`). It now checks `list_device_farm_accounts`, uses `create_mobile_app`'s own `device` / `os_version` / `app_url`, leaves `app_url` out when the build is uploaded to the app (APK or `.ipa`, sent to BrowserStack for each run), and gives the iOS rules (a signed `.ipa`, an iPhone device).
- `mobile-start` and `mobile-test` say in their descriptions which one a request belongs to.
- Reviewed by Sonnet: 1 must-fix (iOS builds are uploaded for you; the docs said otherwise) and 3 smaller, all addressed.

## 0.3.9 — 2026-10-11
- **crawl-to-tests loads 9 tools up front instead of 23** (#634). A loaded tool is paid for on every later turn of the session. The preload is now `get_working_context`, `get_tool_gotchas`, `find_ui_tests`, `get_crawl_digest`, `validate_ui_test_yaml`, `create_ui_test_from_yaml`, `run_ui_test`, `update_ui_test_from_yaml`, `get_execution_status`, written out as one literal `select:` string with the server prefix on every name. Every other tool is loaded by name at the step that uses it: picking an app with nothing named, older servers (all four list tools), adding a login (with `crawl_by_target` for the re-crawl), the first crawl, testability, run-all, one element's detail and the full action list. A rule says how to load one, and that a tool not loaded cannot be called.
- **Several servers:** `get_working_context` is loaded on each server before it is called there (it was called before anything was loaded).
- **Wait times.** Rule 2 and `reference.md` said `config.timeout: 15` means 15 ms, from a 0.3.5 measurement. Servers from v4.8.20 read a number of 600 or less as seconds, on a step and in `config:` alike. The skill keeps writing milliseconds.

## 0.3.8 — 2026-10-11
- API-test tools by their new names (`execute_api_scenario`, …) — every server has them (#628).

## 0.3.7 — 2026-10-10
- crawl-to-tests starts with `get_working_context`, never an unfiltered list (#620).
- crawl-to-tests reference split: what a draft needs is read once; commands, errors and step detail only when needed (#620).
- crawl-to-tests points at `steps.md`; `connect` mentions `/mcp/ui`, `/mcp/api` and `/mcp/performance` (#617).
- crawl-to-tests: shared addresses, several logins, an unreadable crawl, and a fallback older servers can run.
- crawl-to-tests: several matched targets — ask which target.

## 0.3.6 — 2026-10-05
- **Web UI tests run on Playwright only, for now.** `crawl-to-tests` (new Test rule 9) and `run-test` always run with `drivers=["PLAYWRIGHT"]` and save tests with `driver="PLAYWRIGHT"`, and refuse WebDriver even when asked, explaining why. The engines don't behave the same yet: `:has-text()` is rejected on WebDriver, and a page load that times out is reported as passed there. `run_ui_test_suite` gets `drivers=["PLAYWRIGHT"]`; `run_by_tag` (no engine parameter) is used only when every UI test it queues is saved as Playwright.

## 0.3.5 — 2026-10-05
- **crawl-to-tests: a fixed first move at the very top.** Find the ProofArc servers. If there's more than one, the first reply is only "Which ProofArc do you want to work in?". Then load that server's tools and call them as tools, never through Bash. In the user's real setup (installed plugin, ordinary folder, Haiku, two ProofArc servers), 0.3.4 asked the instance question in 1 of 3 runs, and in one run tried Bash and gave up. 0.3.5 asks it in 5 of 5 runs (8–19 s), and the full flow instance → app → environment → suggested tests passed in 2 of 2 runs (about 60 s).
- **New: `tools/drive_agent.py`** plays the user through a scripted conversation (`claude -p --resume`), checks each reply against regexes, the skill started and forbidden tools, and writes a transcript. Scenarios are in `tools/scenarios/`.
- Release rule: the driver scenarios must pass in the user's real setup before a push.
- **crawl-to-tests: approval gate.** `create_ui_test_from_yaml` and `run_ui_test` are never called in the same reply as the plan; a test the user names that isn't on the list gets a plan and a stop.
- **crawl-to-tests: never show a plan that breaks a Test rule**, not even as one option beside a better one.
- **crawl-to-tests: platform gotchas first.** Before the first draft the skill calls `get_tool_gotchas("create_ui_test_from_yaml")` and treats them as binding.
- **crawl-to-tests: tests are saved as Playwright** (`driver="PLAYWRIGHT"`), because the selectors it writes (`:has-text()`, `text=`, `:visible`) don't work on WebDriver.
- **crawl-to-tests: tools are called directly**, never through Bash, curl or a sub-agent; one failing server (or `claude.ai proofarc`) says nothing about the others.
- **tools/drive_agent.py: goal mode and a controlled setup.** `goal` (answer rules, `until` + `until_tools`, `approve_say`), `mcp_servers` (only the named servers, from a 0600 file), automatic updates off during a drive, and a retry when `claude` is briefly missing.
- **crawl-to-tests: one wait time per test.** Rule 2 and `reference.md` now set the wait time once in a `config:` block with `timeout: 15000` (milliseconds) and use a step's `timeout:` only to override it. The examples drop their per-step timeouts. Measured on a live instance, Playwright: no timeout → 30 s; top-level `timeout:`/`defaultTimeout:` → ignored (30 s); `config.timeout: 5000` → 5 s; plus a step `timeout: 2000` → 2 s; `config.timeout: 5` → 5 **ms**, because config is never read as seconds. (Playwright; WebDriver step-override timing to confirm.)
- **crawl-to-tests: wait for the data, not the frame.** On a page that loads a list, the final check waits for a row or known item. A search box or toolbar that renders before the data proves nothing, and the screenshot shows an empty page.
- **crawl-to-tests: the final check must fail if the action did nothing.** In a driven trial, the skill built two search tests that pass even when search is broken: one checked "Pliers" anywhere on the page, the other a Pliers card, and the home page already shows both. The skill's own plan example ("check Pliers appears") taught it. Rule 7 now says: look at the starting page in the crawl, never check something already there or text on `body`, check what the action creates (a results caption, count, toast or badge). Every plan carries a **Fails if … did nothing** line. On Toolshop, `[data-test="search-caption"]` containing "pliers" was confirmed to appear only after a search (a wait for it on the home page failed).
- **crawl-to-tests: one failing server is only that server.** A 503 from one connector made the agent tell the user that ProofArc was down, while another server worked.
- **crawl-to-tests: a shared name ("Toolshop") lists the matching apps.** The agent had picked one of two Toolshop apps itself.
- **tools/drive_agent.py: checks the YAML the agent creates**, not only its replies: `SEND_KEYS` without `CLEAR`, a text check on `body`, and (per scenario, `start_page_rx`) a final check on something already on the starting page. Both weak tests from the trial are caught (also when steps are written in flow style or with `selector` before `action`); a correct test passes.
- **crawl-to-tests: text selectors and hidden copies.** `text=Foo` waits on the first element containing Foo, which on a real app was a closed menu item or a hidden duplicate label (even with exact text), so the wait timed out while the text was on screen. Rule 6 now says to add `>> visible=true`. Gotcha #192.
- **crawl-to-tests: when a run fails, read its screenshot first.** Two causes seen on a real app: an element the crawl lists but that is hidden on load (the crawl has no visibility flag), and a dialog covering the page (closed with Cancel/X, never Skip/Save). The deliberately broken proof run is named in the report so it isn't mistaken for a real failure. Platform gotchas #190 and #191 carry the same rules for agents without the plugin.
- **test-report: new `templates/run-report.ftl`** (the run report layout). One section per test: its runs side by side (one card per engine), a note when engines disagree, the steps of the worst run, and a panel per failed step with its error and screenshot name. Rendered by the platform via `render_report(template_source=…)`; custom templates can't be saved on the platform, so the skill ships it. Tested on real runs (WebDriver + Playwright pair, a passing run, a failed navigation).
- **crawl-to-tests/reference.md: tips and banners.** A pop-up shown on every page (e.g. "Got it") is dismissed once after login, but only if dismissing it changes nothing on the account.

## 0.3.4 — 2026-10-02
- **No need to say "ProofArc":** plain requests such as "create UI tests for Toolshop" or "write some web tests for the shop" start `crawl-to-tests` in an ordinary folder. Before, Haiku treated them as "write test code locally" and searched the disk. A/B-tested with Haiku: 12 of 12 runs over 4 phrasings with ProofArc connected. A developer asking for Playwright code in their own repo with no ProofArc server doesn't trigger it (0 of 6), and the skill body says to stop in that case. `create-test` no longer requires the word ProofArc either.
- **Connecting with environment variables:** `connect-proofarc.sh` reads `PROOFARC_URL`, `PROOFARC_USERNAME` and `PROOFARC_PASSWORD` when they're set and asks only for what's missing, so Claude can connect for you. It never prints the username or password. Without a terminal, a missing value is reported instead of hanging. Tested non-interactively against a live instance.
- **connect skill:** checks which variables are set, using `printenv` in the user's own shell (works in zsh and bash) and showing only the address. If the user names a different address than `PROOFARC_URL`, it asks first and never sends saved credentials elsewhere. If variables are missing, it shows the lines to add to the shell profile.
- **crawl-to-tests:** "not connected" now separates a configured server that failed (`/mcp` → Reconnect) from no server or a 401 (the `connect` skill). The app-list example uses neutral names.
- Reviewed by Fable: 2 must-fix and 6 should-fix found, all addressed.

## 0.3.3 — 2026-10-02
- **webui-test removed.** "create UI tests for Toolshop" was starting it instead of `crawl-to-tests`, because its description quoted that phrase to redirect it. It then asked for the project, URL and behaviours. Its action and error tables moved to `crawl-to-tests/reference.md`. There's now one way into web UI testing.
- **crawl-to-tests:** §8 is in order (build and run, then what to do when a run fails). The skill reads `reference.md` before drafting the first test. A login being saved is checked with `list_environment_credentials`. The preload list adds `add_environment_credential`, `list_environment_credentials` and `run_by_tag`.
- **crawl-to-tests/reference.md:** cross-references name SKILL.md sections.
- **connect-proofarc.sh:** prints the address and server name it uses.
- **crawl-to-tests:** `run all` names its call: `run_by_tag` (dry run first).
- Reviewed by Fable before release: 9 findings on 0.3.2 fixed, then 2 must-fix and 4 should-fix on 0.3.3 fixed. "`target` is the id" was confirmed on live instances.

## 0.3.2 — 2026-10-02
- **crawl-to-tests:** nine non-negotiable test rules now come first. Command table, selector and parameter detail, and the wrong-vs-right example moved to `crawl-to-tests/reference.md`.
- **crawl-to-tests:** suggested tests must follow the rules (no opening a record directly) and name the check they end with.
- **crawl-to-tests:**
  - one login setup (the Authenticated Web UI Flow)
  - `target` always means the target's id
  - every tool used is in the preload list
  - failed runs: the skill fixes its own mistakes and asks only about the site
- **create-test:** a website or URL goes straight to crawl-to-tests.
- **webui-test:** now a reference for writing one test by hand. Timeouts are in milliseconds.
- **project-setup:** `create_application` signature includes `application_type`.
- **run-test:** proving a test can fail names the update tools, and the test must be green again afterwards.
- **connect-proofarc.sh:** handles `host:port`, paths and addresses without `https://`.
- Fixes the 20 findings from Fable's review of 0.3.1. 0.3.2 itself was pushed before its own review; that review's findings are fixed in 0.3.3.

## 0.3.1 — 2026-10-02
- **crawl-to-tests:**
  - rules made mandatory: no record ids, journeys start from real entry points, wait before every interaction
  - wrong-vs-right journey example, proven on Toolshop
  - checks for elements that appear only after an action
  - crawl labels can be truncated

## 0.3.0 — 2026-10-02
- **New skill: crawl-to-tests.** An interactive guide from application → project → environment → crawl, to a summary, testability score, suggested tests or your own scenario, then build, run and prove. Commands: `find`, `show`, `stable`, `explain`, `scenario`, `test`, `where`, `fixlist`, `more`, `done`.

## 0.2.0 — 2026-10-01
- Plugin renamed `proofarc-skills`.
- New skills: api-test, mobile-test, performance-test, connect (with `connect-proofarc.sh`).
- MIT licence.

## 0.1.0 — 2026-09-29
- First skills: create-test, project-setup, webui-test, run-test, test-report.
