# Unified deal monitor (development)
Local only: Django development server, not production ready. Existing Astro and Scrapling files are retained during migration.
```sh
export DJANGO_SECRET_KEY="$(openssl rand -hex 32)"
export MONITOR_DB_PASSWORD="$(openssl rand -hex 24)"
docker compose -f compose.monitor.yaml up -d --build
docker compose -f compose.monitor.yaml exec web python manage.py createsuperuser
```
Open http://localhost:8098 or http://HOST-LAN-IP:8098. Sign in with the account you created. Database persists in a named volume. Keep the same database password on subsequent starts. Do not expose this debug server to the public internet.
Current scope: create, list and delete multiple per-user USD alerts. No automatic monitoring or notifications yet. Next: edit/pause, integrate Scrapling, scheduler, notification delivery, production WSGI and Oracle deployment.

## Authorized live category discovery
Live retrieval is disabled by default. Set `APPROVED_CATEGORY_URLS` in the root `.env` to a space-separated list of exact HTTPS category URLs for which the operator has verified permission and applicable access policies. Do not use credentials, redirects, or blocked sources. Recreate only the web service with `docker compose -f compose.monitor.yaml up -d --build web`; retain the existing database password and volume. In a campaign, choose live collection, enter an approved URL and the retailer-specific CSS selectors, and confirm authorization. Check the imported deals against the source. Offline HTML import remains available. No scheduled collection yet.

## Repeat collection status
Run `docker compose -f compose.monitor.yaml exec -T web python manage.py collect_categories` for active saved sources. The deal page shows the last repeat scan time, success/empty/failure and product count. Empty scans may indicate changed selectors, not absence of deals. Scheduling remains opt-in and must respect retailer limits.

## Opt-in scheduled collection
After verifying permission and permitted frequency for every saved source, set COLLECTION_INTERVAL_SECONDS in .env (minimum 3600; increase as needed). Start the web service first and wait for migrations, then run `docker compose -f compose.monitor.yaml --profile collector up -d --build collector`. Inspect logs with `docker compose -f compose.monitor.yaml logs -f collector`. Stop with `docker compose -f compose.monitor.yaml stop collector`. The worker scans immediately and waits the configured interval after completion. PostgreSQL advisory locking prevents overlapping scheduled workers, manual commands and category imports. Busy requests are rejected or skipped; retry later. SQLite locking is single-process only. No approved URLs means no authorized live retrieval. Do not enable the profile until retailer permission and frequency are verified.

## Retailer source presets
Set CATEGORY_SOURCE_PRESETS to a JSON object keyed by preset ID, each containing label, listing_url, item_selector, title_selector, price_selector, reference_selector and url_selector. Only configure verified selectors for authorized sources. Choose the preset and its exact URL on the import page; the five selectors can be omitted. The live URL allowlist still applies. No retailer presets are bundled until verified.

- Shared category collection lock: manual imports and one-shot commands now use the same PostgreSQL advisory lock as scheduled collection. CI verification pending; next: source removal and per-source rate limits.

- Saved live sources can be removed by the campaign owner from the category import page. Removal shares the collection lock, preserves existing deals, and stops repeat collection until a new source is saved. Next: per-source rate limits and authorized live verification.

## Retailer request spacing
Live attempts share a persistent one-hour minimum cooldown per hostname across manual and scheduled collection, including failed attempts. Set CATEGORY_COOLDOWN_SECONDS in both service environments to a larger value when required by retailer policy. Campaigns sharing a hostname may be skipped until the cooldown expires; fair scheduling is a follow-up. Offline imports are unaffected.

Scheduled collection prioritizes never-scanned campaigns, then oldest scan attempts, so campaigns sharing a hostname take turns across cooldown windows. Set CATEGORY_COOLDOWN_SECONDS in the root .env; Compose passes it to both web and collector. Recreate both services after changing it.

- Authorization preflight rejects unapproved category URLs before consuming the shared host cooldown; actual network attempts still reserve a slot. Live retailer validation remains outstanding.
