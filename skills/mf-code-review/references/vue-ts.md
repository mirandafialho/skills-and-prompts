# Vue 3 / TypeScript review checklist

Reminders of what tends to go wrong in Vue 3 + TypeScript code. Check the Vue version (some reactivity rules changed in 3.5) and the project's own review rules first. Language-level JS/TS issues (promises, coercion, mutation, unsafe types) are in `javascript-typescript.md`.

## Contents
- Reactivity
- Props, emits and component contracts
- Lifecycle and side effects
- Async and data fetching
- Templates
- Security
- Performance
- TypeScript
- State (Pinia) and tests

## Reactivity
- Destructuring a `reactive()` object (`const { a } = state`) or a store (`const { x } = useStore()`) loses reactivity. Use `toRefs`, or `storeToRefs` for Pinia state and getters.
- Props destructuring: reactive only with `defineProps` destructure in Vue 3.5+; in older versions, or when destructured from `props` inside `setup()`, it loses reactivity.
- Replacing a whole `reactive()` object (`state = {...}`) breaks the link; mutate it or use `ref`.
- `ref` values read without `.value` in script (TS usually catches it, but not in `any`-typed code).
- `computed` with side effects (API calls, mutations, emits) or a computed being written to without a setter.

## Props, emits and component contracts
- Mutating a prop (or a nested field of an object prop) inside the child. Emit an event or use `defineModel`.
- `defineEmits` typed, and emitted names match what parents listen for.
- Required vs optional props match how parents actually use the component; defaults for object/array props come from a factory.
- Changing a shared component's props or events: are all the call sites updated? (`rg "<ComponentName"`.)

## Lifecycle and side effects
- `addEventListener`, `setInterval`, `setTimeout`, WebSocket/Echo subscriptions, observers created in `onMounted` are cleaned up in `onUnmounted` (or `onScopeDispose`).
- `watch` with `deep: true` on big objects, or `immediate` watchers duplicating an `onMounted` call (double fetch).
- Watchers that set the value they watch (loops).

## Async and data fetching
- Race conditions: a search or filter that fires a request per keystroke and assigns whichever response arrives last. Use abort (`AbortController`), a request id check, or debounce.
- Promises not awaited or without error handling; loading flags not reset in `finally`.
- Errors swallowed (`catch {}`) so the user sees nothing.
- Requests in a `v-for` child component (N requests for N rows) that should be one request in the parent.

## Templates
- `v-for` without `:key`, or `:key="index"` on lists that are reordered, filtered or have items removed (wrong rows get the wrong state).
- `v-if` and `v-for` on the same element (in Vue 3 `v-if` runs first and can't see the loop variable).
- Heavy logic in templates that belongs in a computed.
- Accessibility basics on new UI: buttons are `<button>`, inputs have labels, icon-only buttons have `aria-label`.

## Security
- `v-html` with anything that can contain user input (deal notes, contact names, email bodies, rich text from the API): XSS. Sanitize (e.g. DOMPurify) or render as text.
- Building URLs or `href` from user data: `javascript:` URLs, open redirects. Use `encodeURIComponent` for query params.
- Tokens or personal data in `localStorage`, in URLs, or in `console.log` left in the code.
- Authorization done only in the frontend (hiding a button) for an action the API doesn't also check.

## Performance
- Rendering very large lists without pagination or virtualization.
- New heavy dependencies imported in a shared bundle; routes and big modals not lazy-loaded (`defineAsyncComponent`, `() => import(...)`).
- Expensive computeds or methods called from templates on every render.
- Large objects that never change made deeply reactive (`shallowRef` / `markRaw`).

## TypeScript
- New `any`, `as unknown as X`, `@ts-ignore`, or non-null `!` hiding a real possible null.
- API response types written by hand that don't match what the backend returns (check the Laravel Resource or controller).
- Optional chaining that silently turns a bug into `undefined` on screen.
- Enums/union types updated in one place but not in switches that handle them (exhaustiveness).

## State (Pinia) and tests
- Store state mutated from outside actions in ways that bypass the store's rules; store state that is really local component state.
- State not reset on logout or tenant switch (data leaks between accounts on the same browser).
- New logic in composables or stores has Vitest tests; component tests cover the behaviour the change adds, not implementation details.
