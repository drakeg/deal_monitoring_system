# Self-service Deal Radar

Current increment: persistent optional campaign retailer relationship, live directory name display, preserved historical name on deletion, tenant-scoped selection. Existing campaigns remain unlinked. Next: reusable collection sources and preview. CI pending.

- Current increment: select an enabled, customer-owned saved retailer when creating a campaign; preserve manual retailer names and existing campaigns. Selection copies the name, not a persistent relationship or network authorization. Regression coverage submitted; next: reusable source linkage and preview.

Current sprint: customer retailer directory, owner isolation, create/edit/disable and navigation. Acceptance: two users cannot access each other's records. Next: connect reusable sources to campaigns and provide safe configuration preview. No live network authorization is granted by directory entries. Prioritize customer workflows over further minor cooldown refinements.

## Historical holiday delivery

1. Campaign CRUD and owner isolation (current).
2. Authorized retailer feeds and fixture-backed discovery.
3. Filterable deal feed and manual scan.
4. Scheduled scans, deduplication and price history.
5. Notifications and deployment hardening.

Each sprint requires tests and local Compose smoke checks. Preserve database volumes. Free hosting first; no paid resources without approval.

- Campaign deal feed implemented. Offline Scrapling UI scan submitted for CI; live source integration remains next.

- Authorized category HTML export import: bounded parsing, owner isolation, deduplicated persistent deals; CI pending. Live retailer fetching remains outstanding.

- Live category collection: exact URL allowlist via APPROVED_CATEGORY_URLS (space-separated, default disabled), direct HTTPS without redirects, bounded HTML, existing campaign importer. CI and live authorization verification pending.

- Compose configuration: pass the operator-approved category URL allowlist to the web service, disabled by default. Live retailer validation and scheduled collection remain pending.

### Repeat category collection
Successful authorized live imports save the campaign URL and selectors. Run `python manage.py collect_categories` from the monitor application environment to collect active campaigns once. The exact URL allowlist is checked again on every fetch. Run only one instance at a time, at a frequency permitted by the retailer. Automatic scheduling, source removal controls and live retailer validation remain pending.

- Shared category collection lock: manual imports and one-shot commands now use the same PostgreSQL advisory lock as scheduled collection. CI verification pending; next: source removal and per-source rate limits.

- Saved live sources can be removed by the campaign owner from the category import page. Removal shares the collection lock, preserves existing deals, and stops repeat collection until a new source is saved. Next: per-source rate limits and authorized live verification.

- Repeat collection, scheduling and source controls implemented; price observation persistence submitted for CI. Live retailer validation remains outstanding.

- Retailer request spacing: persistent host-wide cooldown with regression coverage submitted; live retailer validation remains pending.

- Shared-host fairness: oldest attempted campaign first, including never-scanned campaigns; cooldown unchanged. Regression coverage submitted for CI.

- Authorization preflight rejects unapproved category URLs before consuming the shared host cooldown; actual network attempts still reserve a slot. Live retailer validation remains outstanding.

- Harden malformed category URL handling with regression coverage; CI and authorized live retailer verification remain pending.

- Reject unsupported retailer response character encodings as collection errors; regression coverage submitted for CI. Live authorization verification remains pending.

- Normalize DNS and HTTPS transport failures to collection errors, with mocked regression coverage; CI and authorized live verification pending.

- Reject raw ASCII controls and spaces before category URL parsing or cooldown reservation; regression tests submitted. Authorized live verification remains pending.

- Reject raw non-ASCII category URLs before network access; configure percent-encoded paths and ASCII hostnames. Regression coverage submitted; live authorization remains pending.

- Reject multicast DNS answers, including mixed public/multicast results, before HTTPS connection; regression coverage submitted. Live authorization remains pending.

- Explicit HTTP 429 collection error stops the request without retry or body parsing; existing persistent host cooldown remains in force. Regression coverage submitted; retailer-specific Retry-After scheduling and live authorization remain pending.

- Invalid or overflowing cooldown configuration now fails closed before reserving a request; regression coverage submitted. Persistent Retry-After scheduling remains pending.

- Persist valid HTTP 429 Retry-After deadlines across campaigns sharing a retailer host; retain normal cooldown and add regression coverage. CI and live verification pending.

- PR #87 merged; all three main workflows passed. Honor Retry-After on HTTP 503 as well as 429, with mocked response and HTTP-date regression coverage submitted for CI. Live authorization remains pending.

- PR #90 merged; all three main workflows passed. Normalize HTTP Retry-After optional whitespace before parsing so valid padded delta-seconds retain retailer-requested spacing; regression coverage submitted. Live authorization remains pending.

- PR #91 merged; all three main workflows passed. Valid but unrepresentable Retry-After delta-seconds now fail closed with a persistent maximum-horizon deadline; regression coverage submitted. Live authorization remains pending.

- PR #92 merged; all three main workflows passed. Normalize Retry-After dates to UTC before persistence and fail closed on timezone conversion overflow; regression coverage submitted. Live authorization remains pending.

- PR #93 merged; all three main workflows passed. Strip leading zeroes from Retry-After delta-seconds before integer conversion to avoid indefinite cooldowns for representable delays; regression coverage submitted. Live authorization remains pending.

- PR #94 merged; all three main workflows passed. Honor every Retry-After header on throttled responses, preserving the longest valid deadline; regression coverage submitted. Live authorization remains pending.

- Reject empty URL userinfo in operator-approved category URLs before DNS resolution; regression coverage added. Live authorization remains pending.

- Reject raw fragment delimiters, including empty fragments, in approved category URLs before network access; regression coverage added. Live authorization remains pending.

- Preserve explicit empty query delimiters in approved category request targets so the transmitted URL matches operator authorization; mocked regression coverage submitted. Live authorization remains pending.

- Reject ambiguous double-slash category paths before network access because Python HTTP clients may normalize the request target; regression coverage submitted. Live authorization remains pending.
