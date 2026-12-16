# Node.js review checklist

Reminders of what tends to go wrong in server-side and CLI JavaScript/TypeScript on Node.js. Language-level items (equality, promises, mutation, types) are in `javascript-typescript.md`. Check the Node version first (`engines` in `package.json`, `.nvmrc`, Dockerfile, CI config), the module system (`"type": "module"` or CommonJS), and the framework (Express, Fastify, NestJS, Hono...) and its version.

## Contents
- Event loop and blocking work
- Errors and process lifetime
- Input validation and injection
- Files, paths and child processes
- HTTP servers and routes
- Outbound HTTP and external services
- Config, secrets and logging
- Crypto and auth
- Databases
- Streams and buffers
- Memory and shared state
- Dependencies and packaging
- Tests

## Event loop and blocking work
- Sync APIs in a request path block every request on the process: `fs.*Sync`, `child_process.execSync`, `crypto.pbkdf2Sync` / `scryptSync`, `zlib.*Sync`. Fine at startup and in CLI scripts.
- CPU-heavy work in a handler (big `JSON.parse` / `JSON.stringify`, image or PDF processing, large sorts, hashing in a loop): move it to `worker_threads` or a queue.
- A ReDoS-prone regex on user input blocks the whole server, not just one request.
- Callback APIs mixed with promises: a callback called twice or never. Prefer `node:fs/promises`, `util.promisify`, `events.once`.
- `EventEmitter`s: an `'error'` event with no listener crashes the process; listeners added per request on a long-lived emitter leak (`MaxListenersExceededWarning`).

## Errors and process lifetime
- An unhandled promise rejection terminates the process by default: one floating promise in a handler can take the server down.
- `process.on('uncaughtException')` that logs and carries on: the process is in an unknown state; log and exit, let the supervisor restart it.
- Express 4 does not catch errors thrown in `async` handlers: they hang the request or become unhandled rejections unless wrapped or passed to `next(err)`. Express 5 does handle them; check the version.
- Graceful shutdown on `SIGTERM`: stop accepting connections, finish in-flight requests and jobs, close DB pools. `process.exit()` in library code, or before logs and writes are flushed.
- Error responses that leak stack traces, SQL or internal messages outside development.

## Input validation and injection
- Request body, query, params, headers and cookies validated at the boundary (zod, joi, ajv, class-validator, framework schemas). `req.query.id` can be an array (`?id=1&id=2`) or, with `qs`, an object.
- SQL built with template strings or concatenation; use parameters or the query builder. `ORDER BY` / column names from input need an allowlist.
- NoSQL operator injection: a JSON body like `{ "password": { "$ne": null } }` passed into a Mongo query. Check types are primitives.
- Prototype pollution: request bodies deep-merged into objects (`lodash.merge`, `defaultsDeep`, custom merge) with `__proto__` / `constructor` keys.
- SSRF: fetching a URL taken from user input. Allowlist hosts, block private and metadata IPs (`169.254.169.254`), watch redirects.
- `vm` / `vm2` are not security sandboxes; `eval` or `new Function` on input.
- Template engines rendering with unescaped output (`<%-`, `{{{ }}}`, `!=`) on user data.

## Files, paths and child processes
- Path traversal: `path.join(base, userInput)` lets `../` escape. Resolve the path and check it starts with `path.resolve(base) + path.sep`. Same for archive extraction (zip slip).
- `exec` / `execSync`, or `spawn` with `shell: true`, using interpolated input: command injection. Use `execFile` / `spawn` with an argument array.
- Uploads: size limits, type checks on content not just the extension, stored outside the static folder, generated file names.
- Temp files not cleaned up; file handles from `fs.promises.open` not closed in `finally`.
- In ESM there is no `__dirname` / `__filename`; use `import.meta.dirname` (Node 20.11+) or `fileURLToPath(import.meta.url)`. Paths relative to `process.cwd()` break when the process starts from another folder.

## HTTP servers and routes
- Every new route has authentication and authorization, and the middleware is registered before the route, not after. Resources looked up by ID are scoped to the user or tenant.
- Body size limits (`express.json({ limit })`, Fastify `bodyLimit`) and server timeouts (`requestTimeout`, `headersTimeout`, `keepAliveTimeout` behind a load balancer).
- A missing `return` after `res.status(...).send()`: the handler keeps going and fails with "Cannot set headers after they are sent", or runs the action anyway.
- CORS: `origin: '*'` with credentials, or an origin reflected without an allowlist.
- Cookies: `httpOnly`, `secure`, `sameSite`; session secret from config, not a literal.
- `trust proxy` misconfigured: `req.ip` and `req.protocol` wrong, which breaks rate limiting and secure cookies.
- Open redirects: `res.redirect(req.query.next)`.
- Rate limiting on login, signup, password reset and expensive endpoints.

## Outbound HTTP and external services
- `fetch` / HTTP clients without a timeout (`signal: AbortSignal.timeout(ms)`): a slow dependency hangs requests and piles up connections.
- `fetch` doesn't reject on 4xx/5xx; check `res.ok` before parsing. Unread response bodies hold the connection.
- Retries on non-idempotent calls (double charges, double emails), or retries without backoff.
- Fan-out with unbounded concurrency (`Promise.all` over thousands of API calls): rate limits and memory. Use a limit (`p-limit`, batching).
- Webhooks received without signature verification, or verified against the parsed body instead of the raw bytes.

## Config, secrets and logging
- Secrets in code, in committed `.env` files, or in error messages.
- `process.env` values are strings or `undefined`: `process.env.ENABLED === 'false'` is still truthy if checked as `if (process.env.ENABLED)`; `Number(process.env.PORT)` can be `NaN`. Config validated once at startup, fail fast.
- Env read at import time, before the env file is loaded.
- Logging request bodies, `Authorization` headers, cookies, tokens or personal data. `console.log` in server code where the project has a logger.

## Crypto and auth
- Passwords hashed with bcrypt, scrypt or argon2, not MD5/SHA-*.
- Tokens from `crypto.randomBytes` / `crypto.randomUUID`, not `Math.random`.
- Secrets, HMACs or tokens compared with `===`; use `crypto.timingSafeEqual` (on equal-length buffers).
- JWT: `jwt.decode` used where `jwt.verify` is needed; algorithms not pinned; no expiry; secret too short or hard-coded.
- Deprecated or weak ciphers (`createCipher`, ECB mode, a fixed IV).

## Databases
- A client or pool created per request instead of once; pooled clients not released (`client.release()` in `finally`).
- Several writes that must succeed together outside a transaction, or queries inside a transaction that don't use the transaction's client.
- N+1: `await` on a query inside a loop over rows (Prisma, TypeORM, Sequelize, Knex, raw drivers). Use `include` / joins / `IN`.
- Unbounded `findMany()` / `SELECT *` on growing tables; missing pagination.
- Migrations: new filter columns and foreign keys indexed; locking on large tables; a deploy order that lets old code read a dropped column.

## Streams and buffers
- `.pipe()` doesn't forward errors or clean up; use `pipeline` from `node:stream/promises`.
- Ignoring backpressure (the return value of `write()`); reading a whole upload or file into memory when it can be streamed.
- Concatenating string chunks splits multibyte characters; use `setEncoding('utf8')` or collect `Buffer`s and decode once.
- `Buffer.allocUnsafe` not fully overwritten before being sent (leaks old memory); `new Buffer()` (deprecated).

## Memory and shared state
- Module-level variables hold state for every request: a singleton that stores `currentUser`, a tenant ID or request data leaks between users under concurrency. Use parameters or `AsyncLocalStorage`.
- In-process caches and `Map`s that only grow (keyed by user, URL, ID): memory leak. Use an LRU with a size limit or a TTL, and remember that each process or pod has its own copy.
- `setInterval` / timers in long-lived code never cleared, or keeping a CLI from exiting (`unref()`).

## Dependencies and packaging
- A new dependency where Node already covers it: `fetch`, `crypto.randomUUID`, `structuredClone`, `node:test`, `util.parseArgs`, `fs.cp`, `AbortSignal.timeout`. Check that it is maintained, its size, and `postinstall` scripts.
- A package needed at runtime listed in `devDependencies` (breaks with `npm ci --omit=dev` in production), or a dev tool in `dependencies`.
- `package.json` changed without the lock file, or a lock file changed with no manifest change.
- ESM/CJS mismatches: `require` of an ESM-only package on a Node version that can't do it; changed `exports`, `main` or `type` fields that break consumers of a library.
- Features used beyond the declared Node version (`engines`, Docker image, CI matrix).

## Tests
- Integration tests leave servers, DB connections or timers open, so the runner hangs or tests interfere.
- Tests that hit real external services, or depend on the current time, the timezone or test order.
- Env vars or module-level state changed in one test and not restored.
