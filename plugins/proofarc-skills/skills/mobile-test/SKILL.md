---
name: mobile-test
description: Set up and write ProofArc mobile (Appium) tests — register the app on the device farm, find element ids from the uploaded APK/IPA, write one validated test per behaviour, and run it on a real device with the right app login. Use when the test is about a mobile app, an APK/IPA, or "on the phone". A question only about whether or how mobile testing works is `mobile-start`.
---

# Mobile test: app → elements → test → device run

Two different logins, easy to mix up:
- **The device-farm account** (BrowserStack username + access key) is set once per installation by an admin, under
  **Admin → Device farm** (`set_device_farm_account`). Never on the app record: a `userName`, `accessKey` or
  `credentialTag` in `cloud_config` is refused.
- **The app login**, what the test types into the app, is a login in the environment, referenced by tag.

Never put either into a test.

## 1. The app

- `list_device_farm_accounts` (admin only): the farm needs an account with `keySet: true`, or every run is refused
  with `DEVICE_FARM_ACCOUNT_MISSING` before a device is booked. Not set: ask an admin to set it; never ask for the key
  in chat for anything but `set_device_farm_account`. A 403 means the user isn't an admin: carry on and say an admin
  checks it.
- `list_mobile_apps` first. Reuse the app if it's there.
- New app:
  ```
  create_mobile_app(name, platform="ANDROID" | "IOS", project=<project>,
                    app_package=<e.g. com.example.app>,     # Android
                    bundle_id=<e.g. com.example.app>,       # iOS
                    cloud_provider="BROWSERSTACK",
                    device="Google Pixel 7", os_version="13.0",
                    app_url="bs://…")                       # optional; see below
  ```
  - `os_version` must be a full version: `"13.0"`, not `"13"`. A short version fails within about a second, before
    any device is booked. If that happens, it's this setting, not the farm.
  - **Leave out `app_url`** when the build is uploaded to the app record (§2): it is sent to BrowserStack for each
    run, APK and `.ipa` alike. Give `app_url` only for a build the user already has on BrowserStack (`bs://…`).
  - **iOS:** the `.ipa` must be signed for test devices (a store build cannot be installed). An iPhone needs its own
    `device` and `os_version` (e.g. `"iPhone 14"`, `"16"`); a Pixel is not an iOS device. iOS has had few runs so
    far: say so, and check the first run's result closely.
- App login: `add_environment_credential(environment, tag, username, password)` with values **the user gives you**.
  Never fill in a password yourself, not even a public demo one; ask. The test refers to the tag.

## 2. Element ids

- The build (APK/IPA) must be uploaded once. There is no MCP tool for it: ask the user to upload it in ProofArc under **Mobile Testing → Mobile Apps → Upload Binary** on the app's row. Without it, skip the scan and take selectors from the user or an existing test.
- `inspect_mobile_app_static(mobile_app, level="index")` reads ids from the build. No device is used and it costs nothing.
  - Filter with `screen=`, `name=` or `text=`, and `stable_only=true`.
  - The stored result can be read again later with `get_mobile_inspection_digest` and the same filters.
- Take selectors from that inventory, never from guesses or memory. If the scan has no ids (common for React Native and Flutter builds), use selectors from the app's existing tests or ask the user. Say which source each selector came from.

## 3. Write the test

**Reuse before you write.** Once per session, call `list_flows(application)` and
`get_application_properties(application)` for the app's application. A sign-in or any block of steps a flow already
holds is one line, `- flow: <name>` (its `inputs:` on the call). **Every selector and expected text is a property**, never a literal in the test: use the reference exactly
as `references` lists it (`selector: "{{eightsleep.login.email}}"`), and when the application has none for a selector
you found in §2, save it first with `set_application_property` (a group: screen, then control), then reference it.
Logins stay `{{username}}`/`{{password}}`; never put a password, token or key in a property.

First save what the test looks for, with values from the §2 inventory (once per application):
```
set_application_property(application, key="swaglabs", value='{"login":{"username":"accessibility:test-Username","password":"accessibility:test-Password","submit":"accessibility:test-LOGIN"},"products":{"title":"accessibility:test-PRODUCTS"}}')
```
Then the test holds only references, exactly as `get_application_properties` lists them:
```yaml
name: standard user login shows products
steps:
  - action: type
    selector: "{{swaglabs.login.username}}"
    value: "{{username}}"
  - action: type
    selector: "{{swaglabs.login.password}}"
    value: "{{password}}"
  - action: tap
    selector: "{{swaglabs.login.submit}}"
  - action: assert_visible
    selector: "{{swaglabs.products.title}}"
```

- A selector's saved value is `strategy:value`: `accessibility:`, `id:`, `xpath:` or `class:`.
- Don't `tap` a field before `type`; `type` already focuses and clears it. An extra tap costs device time.
- Logins only as `{{username}}` / `{{password}}`. A literal in a password field is refused.
- Write steps in block style, one key per line.
- End with an `assert_visible` for the behaviour the user asked about.

1. `validate_mobile_test_yaml(yaml_text=…, application=<app>)` checks the YAML and saves nothing. `application` is needed when the test calls a flow.
2. `create_mobile_test(mobile_app, name, yaml_text, project, tags)` saves it.

## 4. Run

```
run_mobile_test(mobile_test, environment, credential_tag=<app login tag>, wait=True)
```

- Read the result with `get_mobile_test_executions(mobile_test)`. Each row has `status`, `testOutcome` and `error`.
- **Several devices at once:** `devices=[{"device": "Google Pixel 7", "osVersion": "13.0"}, …]`. That makes one run per device.
- **Refused before booking a device:** a login tag that doesn't exist or is switched off (400 `CREDENTIAL_TAG_NOT_FOUND`), or several logins and none named (400 `CREDENTIAL_AMBIGUOUS`).
- **`error` names an unknown device:** fix the device name against BrowserStack's device list.

Device time is metered. Run once to see it pass, once with the final assertion changed to prove it can fail, then restore it.
