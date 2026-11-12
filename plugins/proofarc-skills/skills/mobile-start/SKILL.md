---
name: mobile-start
description: Answer "is ProofArc mobile testing ready, what do we need, what can it do, MCP or the web app?" and check this instance's mobile setup (device-farm account, mobile apps, uploaded builds) before the first mobile test. Use when someone wants to start or explore mobile testing, asks about Android or iOS support, real devices, a device farm, or an APK/IPA, and no mobile test is being written yet. Not for writing or running a specific test: that is `mobile-test`.
---

# Starting with mobile testing

Answer in this order: **ready?** → **what it can do** → **what you need** → **MCP or web** → **next step**.
Short and plain; the facts below are the only ones to state. Every reply ends with numbered choices.

**Which ProofArc first.** If more than one ProofArc server is connected (tools named `mcp__<server>__…`), ask which
one before anything else, and use only that server's tools from then on. One server: use it without asking.

## 1. Look at this instance first (read only, a few seconds)

Load these by full name in one search (`select:mcp__<server>__list_device_farm_accounts,…`):
`list_device_farm_accounts`, `list_mobile_apps`, `get_mobile_app`, `list_projects`.

- `list_device_farm_accounts`: which farm has an account, and whether its key is set (`keySet`). Never shown: the key.
  It is **admin only**; a 403 means the person is not an admin, so say *"an admin checks Admin → Device farm"* and
  carry on.
- `list_mobile_apps`: the apps already registered, with `platform` and `cloudProvider`. For an app the user cares
  about, `get_mobile_app` shows whether a build was uploaded (a file name and `appSizeBytes`) and the device it runs on.

Report it in one or two lines, e.g. *"BrowserStack account set; 2 Android apps, one with a build uploaded; no iOS
app yet."* If nothing is set up, say that; it is the normal start, not a problem.

## 2. What is ready today

- **Android on real devices, BrowserStack App Automate: ready.** This is the path in regular use. Tests are YAML
  (tap, type, assert…), one format for Android and iOS. Each run brings back pass/fail, screenshots, the session
  video and device logs, in the same run history as web and API tests.
- **iOS on real BrowserStack devices: supported, little used so far.** It needs an `.ipa` signed for test devices
  (not a store build), uploaded to the app in the web app like an APK; it is sent to BrowserStack for each run (or
  the app can name a `bs://` address already on BrowserStack). Suggest doing the first iOS run together with ProofArc.
- **Without any device, free: static inspection.** Reads screens and element ids straight from the uploaded APK or
  IPA in seconds, so tests are written from real ids. Reliable for native apps; React Native and Flutter builds
  carry few ids, and it says so.
- **Sauce Labs:** built in, but not yet used in a real setup; tell ProofArc before relying on it.
- **AWS Device Farm:** not available; a run is refused by name, even though an AWS key can be saved.
- **Own emulators** (local Appium, or emulator pods in your own Kubernetes): possible for advanced setups; talk to
  ProofArc first.

Not supported yet: some Appium steps (gestures, device state, system dialogs; see the docs' YAML page).

## 3. What you need

1. **A device-farm account**: BrowserStack App Automate username and access key. An **admin** saves it once, under
   **Admin → Device farm** in the web app (or `set_device_farm_account`); every mobile run uses it. Never put it on an
   app, in a test or in a chat message to anyone but the admin tool.
2. **The build**: an APK for Android; for iOS an `.ipa` signed for test devices. Plus the app's package name
   (Android) or bundle id (iOS).
3. **A ProofArc project and environment** for the app (the `project-setup` skill creates them).
4. **A test account for the app** if it has a login: saved as a login in the environment, referenced by tag. The test
   types `{{username}}` / `{{password}}`; never a real value.
5. **Device time on BrowserStack.** Each run books a real device and counts against that plan.

## 4. MCP or the web app

Both work on the same data; use each for what it does best:

- **Web app, for the one-time setup and for reviewing runs:** the device-farm account (Admin → Device farm), the
  app (Mobile Testing → Mobile Apps), and **uploading the build, which only the web app can do** (Upload Binary on
  the app's row). The run page shows the video and screenshots.
- **MCP (Claude with this plugin), for writing and running tests:** it reads element ids from the build, writes the
  YAML, validates it before saving, runs it on a device, and proves the final check can fail. That is the part
  where an AI saves the most time.

Recommendation: set up and upload in the web app, then write and run tests over MCP.

## 5. Docs

https://docs.proofarc.ai/mobile-testing/browserstack (setup, devices, iOS) ·
https://docs.proofarc.ai/mobile-testing/credentials (the farm account and app logins) ·
https://docs.proofarc.ai/mobile-testing/static-inspection ·
https://docs.proofarc.ai/mobile-testing/yaml-format (every action)

## 6. Next

Offer, numbered, with a default:
1. Set up the app and write the first test *(recommended when a farm account and a build exist)*: hand off to
   `mobile-test`, carrying what you found in §1.
2. Read the uploaded build's screens and ids first (`inspect_mobile_app_static`, no device): hand off to `mobile-test`
   §2.
3. Create the project and environment first: hand off to `project-setup` (interface `MOBILE_UI`).
4. That's all for now.

**If asked to write the answer as an email or message**, give only that text: the §2–§5 facts in plain sentences,
nothing before or after it.
