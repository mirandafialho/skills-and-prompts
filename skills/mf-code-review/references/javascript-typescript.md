# JavaScript / TypeScript review checklist

Reminders of what tends to go wrong in plain JavaScript and TypeScript, whatever the framework or runtime. Framework-specific items live in `vue-ts.md`, server-side items in `nodejs.md`. Check `tsconfig.json` (`strict`, `noUncheckedIndexedAccess`, `target`) and the ESLint config first: anything they already enforce is not a finding.

## Contents
- Equality, coercion and falsy values
- Async and promises
- Errors
- Objects, arrays and mutation
- Numbers, dates, strings and regex
- Scope, `this` and modules
- Security (browser and DOM)
- Performance
- TypeScript: type safety
- TypeScript: config and public types
- Tests

## Equality, coercion and falsy values
- `==` / `!=` outside the deliberate `x == null` idiom.
- Truthiness checks that drop valid values: `if (count)`, `if (!price)`, `value || fallback` when `0`, `''` or `false` are legitimate. Use `??`, `!== undefined` or an explicit check.
- Values from inputs, query strings, `dataset`, `localStorage` or env vars are strings: `'1' + 1` is `'11'`, `'false'` is truthy. Convert once at the boundary.
- `Number('')` and `Number(null)` are `0`; `parseInt` without a radix or on non-strings; `isNaN('abc')` coerces. Use `Number.isNaN` / `Number.isFinite`.
- `typeof null === 'object'`; arrays need `Array.isArray`.
- `if (arr.indexOf(x))` is false when `x` is at index 0 and true when missing; use `includes`.

## Async and promises
- Floating promises: an `async` call without `await`, `return`, `.catch` or `void` on purpose. Errors become unhandled rejections and ordering is lost.
- `array.forEach(async ...)` does not wait. Use `for...of` with `await`, or `await Promise.all(items.map(...))`.
- `await` inside a loop for independent work runs it serially; `Promise.all` over thousands of items runs it all at once. Look for bounded concurrency on large inputs.
- `Promise.all` rejects on the first failure while the rest keep running; use `Promise.allSettled` when partial results are acceptable.
- `return promise` inside `try` without `await`: the `catch` and `finally` don't cover its rejection.
- `new Promise(async (resolve, reject) => ...)`, or a wrapped callback that never calls `reject`: errors vanish and the promise hangs.
- Check-then-act across an `await` (read state, await, write based on the stale read): race condition.
- `setInterval` with an async callback that can take longer than the interval: runs overlap. Timers never cleared.

## Errors
- `catch {}` or `catch (e) { console.log(e) }` that carries on as if it succeeded.
- Throwing strings or plain objects (no stack trace). Throw `Error` or a subclass; wrap with `{ cause }` to keep the original.
- In TypeScript the catch variable is `unknown` (or `any` in loose configs): `e.message` without `e instanceof Error` narrowing.
- `JSON.parse` on external input without `try`/`catch`, and its result used as a typed object without validation.
- `return` inside `finally` overrides the `try` result and swallows a thrown error.

## Objects, arrays and mutation
- `sort`, `reverse`, `splice`, `fill` and `Object.assign(target, ...)` mutate in place: a problem on arguments, props, shared state or cached data. Use `toSorted` / `toReversed` / `toSpliced` (ES2023) or copy first.
- `sort()` without a comparator sorts numbers as strings (`[10, 9, 1]` → `[1, 10, 9]`).
- Spread and `Object.assign` copy one level only; nested objects stay shared. `structuredClone` for a deep copy; `JSON.parse(JSON.stringify(x))` drops `undefined`, functions, `Map`/`Set` and turns `Date` into strings.
- Objects used as dictionaries with keys from users or external data: `__proto__`, `constructor`, `toString` collide or pollute the prototype. Use `Map`, `Object.create(null)` and `Object.hasOwn`. Hand-written deep-merge of untrusted JSON is a prototype-pollution risk.
- `for...in` gives string keys and walks inherited properties; on arrays use `for...of`.
- `find` returns `undefined` and `findIndex` returns `-1`: is the miss handled?
- `Map` / `Set` / `===` compare objects by reference: two equal-looking objects are different keys.

## Numbers, dates, strings and regex
- Money or quantities in floating point (`0.1 + 0.2`); `toFixed` returns a string and rounds unexpectedly. Use integer minor units or a decimal library.
- Integers above `Number.MAX_SAFE_INTEGER` (bigint database IDs, external IDs) lose precision through `JSON.parse`; keep them as strings or `BigInt`.
- `Date`: months are 0-based; `getDay` (weekday) vs `getDate` (day of month); `new Date('2024-01-15')` is UTC but `new Date('2024-01-15T00:00')` is local time; `setDate` mutates a shared instance; `a === b` on dates compares references (use `getTime()`).
- Timezones: storing or comparing local times; day boundaries computed in the server's or browser's zone instead of the user's. Format with `Intl.DateTimeFormat`.
- A regex with the `g` or `y` flag reused with `.test()` / `.exec()` keeps `lastIndex` between calls, so alternate calls fail.
- User input put into `new RegExp(...)` without escaping; nested quantifiers like `(a+)+` on user input (ReDoS).
- Case-insensitive comparison with `toLowerCase` on user-facing text where `localeCompare(..., { sensitivity: 'base' })` or `Intl.Collator` is meant.

## Scope, `this` and modules
- `var` in new code; closures capturing a loop variable.
- `this` lost when a method is passed as a callback (`setTimeout(obj.save)`, `arr.map(obj.format)`): bind it or use an arrow function.
- Module-level mutable state: shared by every caller of the module (and, on a server, by every request: see `nodejs.md`).
- Circular imports that read a binding before it is initialized; side effects at import time.

## Security (browser and DOM)
- `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, or a framework escape hatch with data that may contain user input: XSS. Use `textContent`, or sanitize (e.g. DOMPurify).
- `eval`, `new Function`, `setTimeout('string')`.
- `href`, `src`, `location` or `window.open` built from user data: `javascript:` URLs and open redirects. Parse with `new URL()` and allowlist the protocol and host; encode query values with `encodeURIComponent` or `URLSearchParams`.
- `message` listeners that don't check `event.origin`; `postMessage(data, '*')` with sensitive data.
- Secrets in client code: anything in the bundle is public, including build-time env vars (`VITE_*`, `NEXT_PUBLIC_*`).
- Tokens or personal data in `localStorage`, URLs or leftover `console.log`.
- `Math.random()` for tokens, IDs or anything security-related; use `crypto.randomUUID()` or `crypto.getRandomValues()`.

## Performance
- O(n²): `includes`, `find` or `filter` on one array inside a loop over another large one. Build a `Set` or `Map` first.
- Event listeners added on every call or render and never removed; `scroll` / `resize` / `input` handlers without throttling, debouncing or `{ passive: true }`.
- Reading layout (`offsetHeight`, `getBoundingClientRect`) and writing styles in the same loop (layout thrashing).
- Deep clones, `JSON.stringify` or regex compilation inside hot loops.
- Closures or caches holding detached DOM nodes or large data (memory leaks in long-lived pages).

## TypeScript: type safety
- Types are erased at runtime. Data from `fetch().json()`, `JSON.parse`, `localStorage`, `postMessage`, env vars or a request body is untyped: an `as User` on it is a guess. Look for validation at the boundary (zod, valibot, a real type guard).
- New `any` (explicit, or implicit from untyped JSON), `as unknown as X`, `@ts-ignore`, `@ts-expect-error` without a reason, non-null `!` on a value that can really be null.
- Type guards (`x is Foo`) and assertion functions that don't check what they claim.
- `record[key]` and `arr[i]` typed as `T` though they can be `undefined` (unless `noUncheckedIndexedAccess` is on).
- `switch` over a union or enum with no exhaustiveness check (`const _: never = x` in `default`): a new member falls through silently.
- `Object.keys(obj) as (keyof T)[]` is unsound: objects can carry extra keys at runtime.
- Generics that are `any` in disguise (`function get<T>(): T` with no constraint or check).
- Hand-written types for API responses that don't match what the server sends; types duplicated instead of shared from one source.

## TypeScript: config and public types
- `tsconfig.json` changes that loosen checks (`strict: false`, `noImplicitAny: false`, new `exclude` entries) or `skipLibCheck` added to silence an error.
- `declare module 'x'` shims or `.d.ts` files that type a package as `any`.
- For a published library: changed exported types, `exports` / `types` fields or a narrowed parameter type are breaking changes for consumers (semver).

## Tests
- New logic has tests; a bug fix has a test that fails without the fix.
- Async tests that don't `await` or return the promise, or `expect` inside a callback that may never run: the test always passes. `expect.assertions(n)` or awaiting helps.
- Fake timers or mocks not restored; tests that depend on the current date, the machine's timezone, or the order tests run in.
- Mocks so broad the test only checks the mock.
