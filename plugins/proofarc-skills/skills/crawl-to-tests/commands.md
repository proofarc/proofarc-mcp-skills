# crawl-to-tests: commands

All of these read the target's stored crawl with `get_crawl_digest(target, …)`. Each takes under a second.

| the user types | call | show |
|---|---|---|
| `find <text>` | `page="*<text>*", level="index"`, then `text="<text>"` | screens whose address contains it, then elements whose label contains it, each with its page |
| `show <page>` | `page="<path or *part*>", limit=500`, **one call**: it lists the page's own controls of every kind (forms, fields, buttons, links). Controls on every page (header, menu, footer, a search form) are left out and only counted when the page has controls of its own; when they are all the page has, they are kept and marked (`sharedKept`). Add `type=` only when the user asks for one kind | that page's own forms, fields, buttons and links, marking which have stable ids. When the answer says `truncated: true`, the page has more controls than came back (`matches` says how many): show what came back, say how many there are in all, and offer them one kind at a time (`type=`) or a search by text (`text=`). Only when the answer has `sharedLeftOut`: tell the user that many header, menu and footer controls were left out and that you can search one by its text (`text=`). When it has `sharedKept`, every control this search matched (on this page, and of this type if you gave one) is also on every other page, so they were kept rather than leaving nothing; if you searched by type, the page may still have controls of its own of another type. With neither, nothing was left out: say nothing about it. A page that isn't in the crawl answers `nearestPages`: offer those |
| `stable <page>` | `page=…, stable_only=true` | only controls with an id a developer chose |
| `explain` | the SKILL.md step 4 results you already have | page groups with counts, forms by page, testability examples |
| `scenario <in your words>` | `get_crawl_digest` per step (`page=`, `text=`, `type=`) | the user's journey mapped onto the crawl, step by step (*Scenarios in the user's own words*, below) |
| `test <screen or idea>` | | 2–3 test ideas for it |
| `where` | | go back to SKILL.md steps 1–2 |
| `fixlist` | `advise_ui(target, full=true)` | a list for the developers: each control with no stable id, its page, and the `data-testid` to add, ranked by how many tests would use it |
| `more` / `done` | | next suggestions / finish |

