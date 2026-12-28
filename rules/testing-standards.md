
## Testing Standards

Follow test-driven development for all meaningful behavior changes.

### Test First

Before writing implementation code:

1. Write or update a test for the required behavior.
2. Run it and confirm it fails for the right reason.
3. Write the smallest implementation that makes it pass.
4. Run the test again.
5. Refactor with tests green.
6. Run the relevant broader test suite before finishing.

A passing test is not automatically a good test. A good test would fail if the behavior were broken.

---

## What Tests Must Prove

Tests should protect:

- User-visible behavior
- Business rules
- Validation rules
- Authorization rules
- API/data contracts
- Database effects
- Integration boundaries
- Regression scenarios

Prefer tests that exercise real code paths.

Do not write tests that merely prove mocks were called, implementation details exist, or mocked values are returned.

A useful test proves observable behavior: UI output, API response, database change, navigation, callback, validation error, side effect, or thrown error.

---

## Testing Hierarchy

Use the highest-confidence test practical for the behavior.

1. Prefer integration-style tests for components, hooks, data flows, API handlers, Supabase logic, and edge functions.
2. Use unit tests for pure utilities, validation logic, transformations, predicates, and small deterministic modules.
3. Use mock-heavy tests only when integration is impractical.

Do not isolate code so much that the test no longer proves the system works.

---

## Mocking Rules

Mock only true boundaries.

Allowed mocks:

- External APIs
- Network failures/timeouts
- Browser APIs unavailable in tests
- Time, randomness, UUIDs, and environment variables
- Auth/session context when auth itself is not under test

Avoid mocking:

- Internal utilities
- Internal components
- Hooks owned by this project
- Validation used by the unit under test
- Supabase/query logic when a test client or integration boundary is practical
- The module being tested
- Child components just to make tests easier

Internal mocks often create tautological tests. Do not mock a value and then only assert that the same value appears.

---

## Forbidden Test Anti-Patterns

Do not:

- Change tests only to match a flawed implementation
- Remove assertions because they fail
- Replace meaningful assertions with snapshots
- Test only that something renders without crashing
- Test only loading state or happy path
- Assert helper calls instead of resulting behavior
- Mock the function/module being tested
- Add broad mocks that bypass the real data flow
- Add `data-testid` where accessible queries work
- Change production code only to satisfy brittle tests
- Skip, weaken, or mark tests todo without a clear reason

If a test would still pass after deleting most of the implementation, it is not a valid test.

---

## Updating Existing Tests

When a test fails after implementation changes, do not rewrite it immediately.

First determine whether the test represents a real requirement.

Before changing the test, answer:

- Did the requirement change?
- Was the old behavior wrong?
- Is the test coupled to implementation details?
- Is the new implementation wrong?
- Would a user, API client, or downstream system observe this difference?

Only update the test when the expected behavior genuinely changed or the old test was poorly written.

Never change a test just to make the new implementation pass.

---

## Required Coverage Areas

Non-trivial test suites must cover more than the happy path.

Consider:

- Empty input
- Missing required fields
- Invalid types
- Null or undefined values
- Empty arrays
- Duplicate records
- Boundary values
- Permission denied
- Unauthenticated users
- Expired sessions
- Loading states
- Empty states
- Error states
- Validation failures
- Network failures
- External API failures
- Supabase errors
- Malformed third-party responses
- Repeated submissions
- Race conditions
- Environment misconfiguration
- Partial success or partial failure

Do not assume optimistic success unless the requirement explicitly allows it.
