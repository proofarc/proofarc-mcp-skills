# ProofArc for Claude Code

Skills that guide your agent through testing with [ProofArc](https://proofarc.ai) over MCP — from "I want to create a test" to a green, re-runnable test and a report. Written for people **using** ProofArc, not for developing it.

## Get started

**You need:**
- [Claude Code](https://claude.com/claude-code)
- your ProofArc address, for example `https://ui-<company>.proofarc.ai`
- a ProofArc username and password with the ANALYST role; your ProofArc contact sends these
- macOS or Linux with `bash` and `python3` (on Windows, use WSL or Git Bash)

**1. Install the plugin.** In Claude Code, type:

```
/plugin marketplace add proofarc/proofarc-mcp-skills
/plugin install proofarc-skills@proofarc
```

**2. Connect to your ProofArc.** The easiest way is to put your details in `~/.zshrc` (or `~/.bashrc`) and open a new terminal:

```bash
export PROOFARC_URL="https://ui-<company>.proofarc.ai"
export PROOFARC_USERNAME="<your username>"
export PROOFARC_PASSWORD="<your password>"
```

Then ask Claude *"connect me"*: it connects for you, without ever showing the password. Without those variables, it gives you a command to run in your own terminal that asks for them.

**3. Restart Claude Code**, then ask *"list my ProofArc projects"*. Seeing your projects means you're ready.

**Later:**
- If ProofArc tools start answering *401 / unauthorized*, run the connect command again and restart Claude Code.
- To get skill updates, run `/plugin marketplace update proofarc` in Claude Code and restart it.

## Skills

| skill | job |
|---|---|
| `create-test` | Starts when you haven't said what kind of test. Works out the kind (web UI, API, mobile, performance, security), then hands off. A website goes straight to `crawl-to-tests`. |
| `project-setup` | Makes sure the project, application, environment and target exist (and a login credential, if needed). Reuses what's there; creates only what's missing. |
| `crawl-to-tests` | Interactive: reads a finished crawl (or a run link like `…/scans/149`), suggests tests the site supports, and walks you through building them one choice at a time. |
| `api-test` | Finds the API spec, reads only the operations needed, and writes one validated scenario per behaviour, with logins by tag. |
| `reusable-flows` | Turns steps many tests repeat (a sign-in) into one flow and moves the tests onto it, one first and proven, then the rest; saves repeated locators as application properties. |
| `mobile-start` | Answers "is mobile ready, what do we need, what can it do, MCP or the web app?", checks this instance's device-farm account, apps and uploaded builds, then hands off to `mobile-test`. |
| `mobile-test` | Registers the app on the device farm, takes element ids from the uploaded build, writes the test, and runs it on a real device. |
| `performance-test` | Turns a passing API scenario into a load test with response-time and error-rate limits, dry-runs it, runs it, and reports p95 and errors. |
| `run-test` | Runs the tests and proves each assertion can fail. |
| `connect` | Connects Claude Code to a ProofArc instance, or reconnects when tools answer 401. |
| `test-report` | Builds a report of any runs — a built-in layout or one you describe (with a branded starter template) — rendered by the platform. |

```mermaid
flowchart LR
  U([I want to create a test]) --> CT[create-test<br/>what kind? what to prove?]
  U3([start mobile testing?]) --> MS[mobile-start<br/>ready? need? MCP or web?] --> MT
  U2([test my website]) --> C2T[crawl-to-tests<br/>app · env · crawl · suggest · build · prove]
  CT -- Web UI --> C2T
  CT -- API --> PS2[project-setup<br/>REST] --> AT[api-test] --> RT[run-test<br/>run · prove · report]
  CT -- Mobile --> PS3[project-setup<br/>MOBILE_UI] --> MT[mobile-test<br/>write · run on device]
  CT -- Performance --> AT2[passing API scenario] --> PT[performance-test]
  CT -- Security --> PB2[ProofArc playbooks]
```

## Try it

- *"I want to create a test"* — it asks what kind.
- *"test https://practicesoftwaretesting.com"* — it finds the app and environment, reads the crawl, suggests a set of tests, then builds the ones you pick.
- *"add a test to project <name> that the contact page shows the email field"* — it reuses the existing setup and adds one test.

## What the skills insist on

- Selectors come from a crawl, never from guesses.
- Credentials live in the environment's vault and are referenced by tag — never written into a test.
- Tests are read-only unless you ask otherwise.
- Every assertion is made to fail once before it's trusted.
- A red test is a finding: the skills report it and never loosen the test to make it pass.
- Web UI tests run on Playwright only, for now. WebDriver isn't supported yet.

## For maintainers

```
.claude-plugin/marketplace.json        # this repo is a marketplace
plugins/proofarc-skills/.claude-plugin/plugin.json
plugins/proofarc-skills/skills/<skill>/SKILL.md
```

Check changes with `claude plugin validate .` and `claude plugin validate ./plugins/proofarc-skills`.

## License

MIT. See [LICENSE](LICENSE).
