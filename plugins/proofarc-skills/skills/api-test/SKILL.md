---
name: api-test
description: Use whenever the user asks to create, write or build an API test — "create an API test for GET https://…/products", "test this endpoint", "check POST /api/users returns 201", "API tests from our Swagger", "test the status codes" — even when ProofArc isn't mentioned. The test is built and run on the connected ProofArc platform (its mcp__…proofarc… tools), not as code or curl. Finds the spec, reads only the operations needed, writes one validated scenario per behaviour with logins by tag, then runs it.
---

# API test: spec → scenario → validate → create

One scenario proves one behaviour. A scenario is a list of HTTP steps run in order, and each step checks its status code.

**Everything goes through the ProofArc tools, called by you.** Never `curl`, Bash or a sub-agent to reach the API or
its docs: ProofArc reads the spec and sends the requests.

## 0. Where the test goes (when the user came here directly)

1. **Which ProofArc:** the tools named `mcp__<server>__…` where `<server>` contains `proofarc`. One: use it. Several:
   ask which, unless the user named the app and only one server has it.
2. **`get_working_context`** with what the user named: the API's address (`url=`), the application or the project.
   One call returns the project, its environments (with `logins` and `defaultLogin`), their targets (`baseUrl`,
   `appTag`) and the project's applications. Use those ids and names for every later call; don't list the whole
   instance (`list_projects` on a large one is long and tells you less).
3. **Something missing** (no project, no `REST_SERVICE` target for that address, `NOT_FOUND`): follow `project-setup`
   to create only what is missing, reusing an application that already has that address, then come back here.
   **`CHOOSE_PROJECT`** or several matching targets: ask, never pick.

## 1. Find the spec

- `detect_api_spec(base_url=<the API's address>)` finds the OpenAPI document. It tries `/v3/api-docs`, `/openapi.json`, `/swagger/v1/swagger.json`, `/api-json` and `/v2/api-docs`. If the address can't be reached, it fails within a second with a clear error. Run it before writing anything.
- The target has no application yet? `get_api_digest` can't answer (a digest is kept per application). Read the spec
  by its address instead: `parse_swagger(url=<specUrl from detect_api_spec>, path_globs=["/products*"])`.
- Read only what you need. `get_api_digest(app, environment, level="index")` gives one line per operation. Then filter:
  - `path="/api/users/*"` and `method="POST"` give the full details of matching operations
  - `field="email"` finds operations using that field
  - `status=404` finds operations that document that code
- No spec? Write the steps from what the user tells you, and say that the paths weren't checked against a spec.

## 2. Write the scenario

```yaml
name: "users — create, read, delete"
baseUrl: "{{baseUrl}}"
appTag: user-service          # the application's app tag
credentialTag: api-admin      # the login this scenario signs in as (omit for a public API)
hooks:
  before:
    - script: "suffix:randomString(8)"   # a new value on every run
steps:
  - name: create
    method: POST
    path: /api/users
    body: {"username": "qa_{{suffix}}", "email": "qa_{{suffix}}@example.com"}
    expect: [201]
    extract:
      _id: $.id               # capture a value for later steps
  - name: read
    method: GET
    path: /api/users/{{_id}}
    expect: [200]
    assert:                   # checks on the response body
      - path: "$.username"
        equals: "qa_{{suffix}}"
  - name: delete
    method: DELETE
    path: /api/users/{{_id}}
    expect: [200, 204]
```

- `path` starts with `/`; `{{baseUrl}}` has no trailing slash.
- **Body checks** (`assert:`): each item has `path` (a JSONPath) and one of `exists: true`, `equals`, `contains`,
  `greaterThan`, `lessThan`. There is no length or "not empty" check: for a non-empty list, check that its first item
  exists (`path: "$.data[0].id"`, `exists: true`).
- Logins:
  - Name the login once with `credentialTag:`.
  - Never write a username, password or token into a step.
  - A step that needs the login's own values uses `{{username}}` / `{{password}}`.
- **Unique values:**
  - `{{$uuid}}` (Postman syntax) is **not** supported and is refused by validation.
  - Declare a generated value in `hooks.before` as `- script: "name:generator"`, as above.
  - Generators: `uuid`, `timestamp`, `isoTimestamp`, `randomInt(min,max)`, `randomString(length)`, `env(NAME)`.
  - The `script:` key is required. The validator's hint shows the form without it, which it then rejects.
- Clean up what you create (the `delete` step above). Read-only is the default; write steps only when the user asked for them.
- **Negative checks (401, 403, 404):**
  - Probe ids that don't exist, never real records.
  - Put a "wrong password → 401" step in its own scenario and run it with `allow_unauthenticated=true`. That sends no `Authorization` header but still fills `{{username}}`.
- Steps that don't depend on each other (a list of input checks, say) must run with `stop_on_failure=False`. Otherwise the first failure hides the rest.

## 3. Validate, then create

1. `validate_api_scenario_yaml(yaml_text, environment)` checks the YAML and saves nothing. Pass `environment` so `{{envVariable}}` references count as known. Fix and repeat until it returns `valid: true`.
2. `create_api_scenario_from_yaml(yaml_text, project, environment, tags)` saves it.
3. To change it later, use `update_api_scenario_from_yaml(scenario, yaml_text)`. It keeps the saved login, target and project.

Many endpoints: write one scenario per behaviour the same way. There is no generator: the old one made scenarios that
could not run.

## 4. Run

Hand the scenario ids to `run-test`. In short:
- `execute_api_scenario(scenario)`, with `environment` only when the user named one (the answer names the environment and login used). It waits for the result (up to 60 seconds) and returns a summary; `timedOut: true` means the run is still going, not failed; an older platform answers with only the `executionId`, and `run-test` says how to poll.
- The execution's `credentialTag` shows which login was used.
- A 400 `CREDENTIAL_AMBIGUOUS` or `CREDENTIAL_TAG_NOT_FOUND` means the run was refused before it started. Fix the login setup; it's not a test result.

A red step is a finding. Never change `expect` to match what the API returned.
