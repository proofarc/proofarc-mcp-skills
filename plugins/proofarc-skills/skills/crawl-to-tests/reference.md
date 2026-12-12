# crawl-to-tests: reference

Detail for `SKILL.md`. The rules at the top of `SKILL.md` win if anything here seems to differ.

What you need to write a test. Read it once, before the first draft. The rest is in separate files, read only when you need them: `commands.md` (when the user types a command), `errors.md` (when a run fails), `steps.md` (detail for SKILL.md steps 1–4).

## Wrong vs right, the same journey
❌ **Wrong** (built in a real trial; it broke):
```yaml
- action: NAVIGATE_TO
  url: "{{baseUrl}}/product/01M3FZ5CD4BXK3PFN6RCYZ3SXY"   # record id: breaks when the data changes
- action: CLICK
  selector: "#btn-add-to-cart"                            # no wait, and a literal: save it as a property
- action: TAKE_SCREENSHOT                                 # no check: proves nothing
```

✅ **Right**: first save what the test looks for on the application, once (Test rule 10). The values come from the crawl:
```
set_application_property(application, key="toolshop", value='{"search":{"box":"#search-query","button":"button:has-text(\"Search\")","caption":"[data-test=\"search-caption\"]","term":"pliers"},"product":{"pliersCard":"a.card:has-text(\"Combination Pliers\")","addToCart":"#btn-add-to-cart"},"cart":{"link":"a[href=\"/checkout\"]","oneItem":"1"}}')
```
Then the test holds only references, exactly as `get_application_properties` lists them:
```yaml
name: "Search pliers, open Combination Pliers, add to cart"
appTag: "toolshop-web-trial"
steps:
- action: NAVIGATE_TO
  url: "{{baseUrl}}/"
- action: WAIT_FOR_VISIBLE
  selector: "{{toolshop.search.box}}"
- action: CLEAR
  selector: "{{toolshop.search.box}}"
- action: SEND_KEYS
  selector: "{{toolshop.search.box}}"
  value: "{{toolshop.search.term}}"
- action: CLICK
  selector: "{{toolshop.search.button}}"
- action: WAIT_FOR_TEXT
  selector: "{{toolshop.search.caption}}"
  expectedText: "{{toolshop.search.term}}"
# ^ this caption is the search's proof (the home page has none); the click below continues the journey to the cart
- action: WAIT_FOR_VISIBLE
  selector: "{{toolshop.product.pliersCard}}"
- action: CLICK
  selector: "{{toolshop.product.pliersCard}}"
- action: WAIT_FOR_VISIBLE
  selector: "{{toolshop.product.addToCart}}"
- action: CLICK
  selector: "{{toolshop.product.addToCart}}"
- action: WAIT_FOR_VISIBLE
  selector: "{{toolshop.cart.link}}"
- action: VALIDATE_TEXT
  selector: "{{toolshop.cart.link}}"
  expectedText: "{{toolshop.cart.oneItem}}"
- action: TAKE_SCREENSHOT
  filename: "cart-has-one"
```
The cart link `a[href="/checkout"]` isn't in the crawl: it only appears **after** something is added. For an outcome like that, run the test once, look at the result (a screenshot or the failing step's message), and then add the check. Say in the plan that this one selector came from the run, not the crawl.

## Selectors and parameters

**Choosing a selector** (the rules below pick the *value*; the value is saved as an application property and the test holds its reference, Test rule 10):
- **No record ids in a test.** A URL or selector containing an id from the data (`/product/01M3FZ5CD4BXK3PFN6RCYZ3SXY`, `#order-4711`) breaks when the data changes. Get to the record **through the UI**: open the listing, then click the item by its visible name (`a:has-text("Combination Pliers")`). Its name is unique and readable. A bare pattern like `a[href^="/product/"]` matches every product, and clicks only the first one on Playwright, which differs from WebDriver.
- **Never use framework state or generated classes**: `ng-untouched`, `ng-pristine`, `ng-valid`, `is-active`, `Mui-focused`, or hashed names like `css-1x2y3z`. They change as the user interacts or with every build. `form.ng-untouched` stops matching the moment a field is touched.
- **Order of preference:** `#id` → `[name="…"]` → `[aria-label="…"]` → `a[href="/exact/path"]` (fixed routes only) → visible text. Say in the plan when a step depends on text.
- Only take selector values from the crawl. Prefer unique attributes: `#id`, `input[name="…"]`, `a[href="/exact/path"]`.
- The crawl's `sel` is often a shared class that matches many elements; don't use that.
- Never invent `data-test` selectors.

**Addresses: always `{{baseUrl}}`, never the site's URL.**
- Write `url: "{{baseUrl}}/category/hand-tools"`, not `https://practicesoftwaretesting.com/category/hand-tools`.
- Put the application's app tag at the top (`appTag: "<appTag>"`). Then `{{baseUrl}}` resolves to the environment's target at run time, and the same test runs on dev, staging or prod unchanged.
- `{{baseUrl}}` has no trailing slash, so always write `{{baseUrl}}/path`.

**Parameters each action really takes** (the validator refuses the wrong ones):
- `NAVIGATE_TO` takes `url:`.
- **Wait time: leave it to the platform.** With no `config: timeout:`, each wait gets 30 s and each page load 60 s. A `config: timeout:` replaces both, page loads included, so `timeout: 15000` stops a slow page at 15 s: don't set one. Put `timeout:` (milliseconds) on a single step only when that step needs longer. A top-level `timeout:` or `defaultTimeout:` outside `config:` is ignored (the wait falls back to 30 s), and so is a wait time given as `value:`. Servers from v4.8.20 read a number of 600 or less as seconds and a bigger one as milliseconds, on a step and in `config:` alike; always write milliseconds.
- `VALIDATE_TITLE`, `VALIDATE_TEXT` and `WAIT_FOR_TEXT` take `expectedText:`. `value:` is only for typing (`SEND_KEYS`).
- **Dropdowns (`<select>`) use `SELECT_BY_TEXT`.** Set `value:` to the option's visible text **copied character for character from the crawl**. Toolshop's option is `"Price (Low - High)"` with a plain hyphen; a dash (`–`) or extra spaces won't match, and the step times out.
  - `SEND_KEYS` fails on a select.
  - The crawl may list a dropdown as `type: input`, so treat a sort, filter or category control as a dropdown.
  - If the crawl doesn't show the full option text, ask the user for it. Don't fall back to `SELECT_BY_INDEX`: option order changes, and the test would quietly pick something else.
  - **Custom dropdowns**, built from `div`s rather than a `<select>`, don't work with the `SELECT_*` actions. `CLICK` the control, then `CLICK` the option by its text.
- **Wait before checking a title.** Single-page apps set the page title after the page loads, so `VALIDATE_TITLE` straight after `NAVIGATE_TO` can read the generic title. Wait for an element on that page first, as in the example. The same goes for validation messages: `WAIT_FOR_TEXT` before asserting them.
- **Other actions** (hover, double-click, read a value, check an attribute, frames, alerts, uploads): load and call `list_ui_test_actions`; it gives each action's required parameters. Check it before using an action not listed here.
- **More detail on one element**, such as its alternate selectors or xpath: load and use `get_crawl_results(job_id, element=<selector>)` rather than re-crawling at a higher level.
- **Wait for something on the page you navigated to**, such as its form, list or heading from the crawl, not the site's header or menu. A header element is on every page, so waiting for it proves nothing.

Example (the property `toolshop.handTools` holds `{"sortBox":"[aria-label=\"Sort products\"]","title":"Hand Tools - Practice Software Testing - Toolshop - v5.0"}`):
```yaml
name: "Hand Tools page opens with the right title"
appTag: "toolshop-web-trial"
steps:
- action: NAVIGATE_TO
  url: "{{baseUrl}}/category/hand-tools"
- action: WAIT_FOR_VISIBLE
  selector: "{{toolshop.handTools.sortBox}}"
- action: VALIDATE_TITLE
  expectedText: "{{toolshop.handTools.title}}"
- action: TAKE_SCREENSHOT
  filename: "hand-tools"
```

**Steps:**
- Navigate, wait, act, wait, then assert the **outcome**, not just a click.
- `CLEAR` before `SEND_KEYS`.
- No `config: timeout:` (it caps page loads too); a step's own `timeout:` only where that step needs longer.
- **A tip or banner on every page** (e.g. a "Got it" pop-up, which shows up on every screenshot): dismiss it once, right after login (`WAIT_FOR_VISIBLE`, `CLICK`, `WAIT_FOR_INVISIBLE`), but only if dismissing it changes nothing on the account (it only sets a cookie or local-storage flag and sends no request; if unsure, ask the user). Each run starts a fresh browser, so the pop-up shows on every run (to confirm per app: if it only sometimes appears, the `WAIT_FOR_VISIBLE` on it would fail the test).
- `TAKE_SCREENSHOT` early.
- `WAIT_FOR_URL` isn't valid; use `VALIDATE_URL`.

## Common actions and their parameters

Load and call `list_ui_test_actions` for the full, current list.

| Action | Parameters |
|---|---|
| `NAVIGATE_TO` | `url` |
| `NAVIGATE_BACK`, `NAVIGATE_FORWARD`, `REFRESH` | — |
| `CLICK`, `DOUBLE_CLICK`, `RIGHT_CLICK` | `selector` |
| `SEND_KEYS` | `selector`, `value` |
| `WAIT_FOR_VISIBLE`, `WAIT_FOR_CLICKABLE`, `WAIT_FOR_ELEMENT`, `WAIT_FOR_INVISIBLE` | `selector`, optional `timeout` (overrides `config.timeout`) |
| `WAIT_FOR_TEXT` | `selector`, `expectedText`, optional `timeout` |
| `VALIDATE_TITLE`, `VALIDATE_URL` | `expectedText` (contains) |
| `VALIDATE_TEXT` | `selector`, `expectedText` (contains) |
| `VALIDATE_VISIBLE`, `VALIDATE_NOT_VISIBLE`, `VALIDATE_ELEMENT_VISIBLE`, `VALIDATE_ELEMENT_EXISTS` | `selector` |
| `VALIDATE_ATTRIBUTE` | `selector`, `attribute`, `expectedText` |
| `EXECUTE_JS` | `script` |
| `TAKE_SCREENSHOT` | `filename` (optional) |
