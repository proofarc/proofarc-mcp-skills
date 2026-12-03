---
name: reusable-flows
description: Turn steps that many ProofArc tests repeat (a sign-in, opening a page, filling an address) into one reusable flow, and move the tests onto it — and save repeated locators as application properties. Use when the user asks to make a flow, reuse a sign-in, de-duplicate or clean up tests, "every test logs in the same way", or to make tests cheaper to maintain. Web and mobile.
---

# Reusable flows and properties

A **flow** is a named list of steps saved on an application. Any web or mobile test of that application calls it in one
line, `- flow: signIn`. A **property** is a locator or expected text saved on the application and referenced as
`{{shop.login.submit}}`. Change either once and every test that uses it follows.

Load the tools by name when you need them: `list_flows`, `get_flow`, `save_flow`, `get_application_properties`,
`set_application_property`, plus the test tools of the kind you are moving (`find_ui_tests`, `get_ui_test`,
`update_ui_test_from_yaml`, `run_ui_test`, `validate_ui_test_yaml`, or the mobile ones).

## 1. Find what repeats

1. Pick the application, then `list_flows(application)`: if a flow already holds these steps, skip to §4.
2. Read the application's tests and find the block they share, step for step (sign-in is almost always first).
   Count them, and say which tests differ inside the block (a screenshot in the middle, another selector): those are
   **not** moved without the user choosing how.
3. Show the user one line: *"18 of 23 tests start with the same 7 sign-in steps. 5 differ (a screenshot inside the
   sign-in). 1. Make a `signIn` flow and move the 18 2. Show me the 5"*. Wait for the answer.

## 2. Literals become properties first, then the flow

**If the repeated block still holds literal selectors or expected text, do this before any flow exists**, or the
exact-match check in §4 can never pass:
1. Save each literal as an application property (§6), e.g. `shop.login.email = #email`.
2. Update the tests that hold the block, replacing each literal with its reference and changing nothing else. Run them:
   each must pass as before.
3. Only now build the flow, from the **updated** block, so its steps already hold the references.

## 3. Save the flow

```yaml
name: signIn
description: Signs in with the run's login and waits for the dashboard
steps:
  - action: NAVIGATE_TO
    url: "{{baseUrl}}/"
  - action: SEND_KEYS
    selector: "{{shop.login.email}}"
    value: "{{username}}"
  - action: SEND_KEYS
    selector: "{{shop.login.password}}"
    value: "{{password}}"
  - action: CLICK
    selector: "{{shop.login.submit}}"
  - action: WAIT_FOR_VISIBLE
    selector: "{{shop.dashboard.ready}}"
```

- The steps are the tests' own (updated) steps, copied exactly. Not improved, not reordered: the point is that every moved test
  runs what it ran before.
- Logins stay `{{username}}` / `{{password}}`; the run's login fills them. Never a literal.
- Something that differs per caller (a category, a product name) is an input: `inputs: [{name: category, required: true}]`
  and `{{input.category}}` in the steps; the caller passes `inputs: {category: "hand-tools"}`. A left-out optional
  input is empty text.
- **Values the block captures and the test reads later.** Look in the moved steps for every capture (a step that
  saves a value under a name, e.g. `variable: orderId`), then search the steps **after** the block for `{{orderId}}`.
  Inside a flow a capture stays the flow's own, so a later step would no longer find it. On web, list each such name
  in the flow's `outputs: [orderId]`; the calling test then reads `{{orderId}}` as before. On **mobile** a flow has no
  outputs: a block whose capture is read after it cannot become a flow. Leave those tests as they are and say so.
- `save_flow(application, yaml_text)`. A flow can call other flows, three deep.

## 4. Move one test first, prove it, then the rest

1. Take one test. Check its first steps equal the flow's steps **exactly**, references included (compare them, don't eyeball).
   Check too that every value the block captures and a later step reads is one of the flow's `outputs`.
2. Replace those steps with `- flow: signIn`, keep every other step, the test's name, login and tags. Update the test
   itself (`update_ui_test_from_yaml` / `update_mobile_test`): it keeps its id and its run history. Never create a copy
   and delete the original.
3. Validate with the application (`validate_ui_test_yaml(yaml_text, application=<app>)`), then run it once. It must
   pass the same way it passed before; the run records the flow version it used.
4. Only then move the others the same way, and run them (`run_by_tag` or one by one). Report: *"18 tests now sign in
   through `signIn` v1; 18 passed."*

## 5. Changing a flow later

`save_flow` on a flow that tests use is refused once with `FLOW_IN_USE`, naming every test and flow it changes. Tell
the user that list, and save again with `confirm=True` only when they agree. Then run the affected tests.

## 6. Properties for every locator

Every selector and expected text belongs in a property, in flows as well as tests; save each one once:
`set_application_property(application, key="shop", value='{"login":{"email":"#email","password":"#password","submit":"button[type=\"submit\"]"},"dashboard":{"ready":"[data-testid=\"dashboard\"]"}}')`
(a group: screen, then control). `get_application_properties` lists the exact references (`{{shop.login.email}}`);
use only those. Properties are test data: never a password, token or key.

## Why it matters

When the sign-in page changes, the fix is one flow instead of every test that signs in. That is also where an AI agent
spends most of its tokens keeping a suite alive: reading and rewriting dozens of tests becomes one edit.
