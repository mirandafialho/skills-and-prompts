# Laravel / PHP review checklist

Reminders of what tends to go wrong in Laravel code. Check the project's Laravel version and its own review rules first; some items don't apply to every project.

## Contents
- Authorization and tenancy
- Validation and mass assignment
- Queries and Eloquent
- Migrations
- Transactions, queues and events
- Caching and Redis
- API responses
- Tests

## Authorization and tenancy
- New route or controller action: is there a policy/gate check (`$this->authorize`, `Gate::allows`, `can` middleware, FormRequest `authorize()`)? A FormRequest whose `authorize()` just returns `true` is no check.
- Lookups by ID from the request (`Model::find($request->id)`, route model binding) must be scoped to what the user may see. In a multi-tenant app, check that the query goes through the tenant (account/company) relation or a global scope, so tenant A can't load tenant B's record by guessing an ID.
- `withoutGlobalScopes()` / `withoutGlobalScope(...)` in new code: is dropping the tenant or soft-delete scope intended?
- Admin-only actions reachable from a regular route group.

## Validation and mass assignment
- `$request->all()` or `$request->input()` passed into `create`, `update`, `fill` or `forceFill`: is the model protected by `$fillable`, or is a validated subset (`$request->validated()`, `safe()->only(...)`) used? Fields like `user_id`, `account_id`, `role`, `is_admin`, `price`, `status` must not come straight from the request.
- Validation rules for new fields: types, max lengths, `exists:` with a tenant scope (`Rule::exists(...)->where(...)`), enums (`Rule::enum`), dates.
- Raw SQL: `DB::raw`, `whereRaw`, `selectRaw`, `orderByRaw`, `DB::select` with interpolated variables (`"... = $id"` or `'... ' . $x`) are injection risks. Use bindings (`whereRaw('x = ?', [$v])`). `orderBy($request->sort)` needs an allowlist of columns.
- File uploads: mime/size validation, storage outside `public/` for private files, no user-controlled paths.

## Queries and Eloquent
- N+1: a relation accessed inside a loop, a Blade `@foreach`, or an API Resource without `with()`/`load()`. Also `$model->relation->count()` (loads everything) where `withCount` or `->relation()->count()` fits.
- A new filter or query parameter: does everything downstream carry it? Paginator links drop it unless `->withQueryString()` (or `->appends()`) is used, so page 2 silently shows unfiltered data. Same for cache keys, exports and redirects.
- Unbounded `->get()` / `->all()` on tables that grow (deals, contacts, activities, logs). Use pagination, `chunkById`, `lazyById` or `cursor`.
- Queries inside loops that could be one `whereIn` or an upsert.
- `first()` where the code then assumes non-null; `firstOrFail()` or an explicit null check.
- `updateOrCreate`/`firstOrCreate` under concurrency without a unique index: duplicates.
- Carbon mutability: `$date->addDays()` on a shared `Carbon` instance mutates it; prefer `CarbonImmutable` or `->copy()`. Timezone: compare and store in UTC, convert for display.
- Accessors/appends that run a query per model when serialized.
- Money as float: use integers (cents) or decimal strings/`brick/money`.

## Migrations
- `down()` should reverse `up()`, or the migration states it is irreversible on purpose.
- New foreign keys and columns used in `where`/`orderBy`/joins get an index.
- On large tables, check what the database locks. PostgreSQL: `CREATE INDEX` without `CONCURRENTLY` blocks writes for the whole build; in Laravel that means a raw statement and `public $withinTransaction = false;`. MySQL/MariaDB: many `ALTER TABLE`s copy or lock the table unless they can run `ALGORITHM=INPLACE`/`INSTANT`, so big tables may need an online schema tool. On any engine, adding a `NOT NULL` column without a default fails on existing rows, and changing a column type rewrites the table.
- Data backfills inside schema migrations on big tables: better as a separate, chunked command or job.
- Renaming or dropping a column that running code (or a queued job payload) still reads: deploy order matters.

## Transactions, queues and events
- Multiple writes that must succeed together are wrapped in `DB::transaction`.
- Jobs dispatched or events fired inside a transaction may run before the commit and read stale data: `afterCommit()` / `ShouldDispatchAfterCommit` / `$afterCommit = true`.
- Jobs should be idempotent (they can be retried): check for duplicate side effects like double emails, double charges, double webhook calls. `$tries`, `$backoff`, `failed()` handling.
- Serializing big models or collections into job payloads: pass IDs.
- Slow external HTTP calls in the request cycle: timeouts (`Http::timeout()`), retries, and whether it belongs in a queue.

## Caching and Redis
- Cache keys include the tenant and every parameter the value depends on, or users see each other's data.
- Writes that change cached data invalidate or update the cache.
- Locks (`Cache::lock`) released in `finally`, with a sensible TTL.

## API responses
- API Resources / `toArray` / `$hidden`: no password hashes, tokens, internal flags or other tenants' data in the response.
- Status codes and error shapes consistent with the rest of the API.
- Sensitive data in logs (`Log::info($request->all())`).

## Tests
- New endpoints have feature tests covering the happy path **and** the authorization failure (another user/tenant gets 403/404).
- A bug fix comes with a test that fails without the fix.
- Factories used rather than hand-built rows; no reliance on test order or real external services (`Http::fake`, `Queue::fake`, `Event::fake`).
