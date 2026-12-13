# crawl-to-tests: commands

All of these read the target's stored crawl with `get_crawl_digest(target, …)`. Each takes under a second.

| the user types | call | show |
|---|---|---|
| `find <text>` | `page="*<text>*", level="index"`, then `text="<text>"` | screens whose address contains it, then elements whose label contains it, each with its page |
| `show <page>` | `page="<path or *part*>"` alone, **one call**: it lists the page's own controls of every kind (forms, fields, buttons, links); controls on every page (header, menu, footer, a search form) are left out and only counted. Add `type=` only when the user asks for one kind | that page's own forms, fields, buttons and links, marking which have stable ids. Only when the answer has `sharedLeftOut`: tell the user that many header, menu and footer controls were left out and that you can search one by its text (`text=`). When it has `sharedKept`, every control this search matched (this type, on this page) is also on every other page, so they were kept rather than leaving nothing; the page may still have controls of its own of another type. With neither, nothing was left out: say nothing about it. A page that isn't in the crawl answers `nearestPages`: offer those |
| `stable <page>` | `page=…, stable_only=true` | only controls with an id a developer chose |
| `explain` | the SKILL.md step 4 results you already have | page groups with counts, forms by page, testability examples |
| `scenario <in your words>` | `get_crawl_digest` per step (`page=`, `text=`, `type=`) | the user's journey mapped onto the crawl, step by step (*Scenarios in the user's own words*, below) |
| `test <screen or idea>` | | 2–3 test ideas for it |
| `where` | | go back to SKILL.md steps 1–2 |
| `fixlist` | `advise_ui(target, full=true)` | a list for the developers: each control with no stable id, its page, and the `data-testid` to add, ranked by how many tests would use it |
| `more` / `done` | | next suggestions / finish |

