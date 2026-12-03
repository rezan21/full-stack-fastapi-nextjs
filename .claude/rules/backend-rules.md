---
paths:
  - "backend/**/*"
---

# Backend Rules

## Structure

- Group code by domain: one package per domain, holding only the modules it needs (router, service, dependencies, models, schemas, exceptions, config). What every domain shares lives at the top level.
- Search for an existing service, type or helper before writing one. Extend it rather than add a second way to do the same thing.

## Layers

- A router parses the request, calls a service and returns a response schema. It holds no queries and no business rules.
- A service holds the logic and the queries. It receives its session and never opens one.
- A dependency loads and checks a resource, such as authentication or ownership, and raises a domain exception.
- Imports point one way, from routers to services to models. Nothing imports a router. A second caller, such as an agent tool, calls the service instead of copying the query.

## API

- Declare every route's response model and the errors it can raise, so the OpenAPI spec and the generated client stay accurate. Regenerate them with every route or schema change.
- Use separate schemas for input, partial update and output. Never return a table model.
- Cap every list's page size. Paginate anything that can grow.
- Answer the same way whether an account exists or not wherever the difference would leak who has one.

## Errors

- Raise domain exceptions that extend a small shared set. Never raise framework HTTP errors from services.
- Never send provider errors, stack traces or secrets to a client.

## Data

- Define a shared field type once and reuse it, so every schema validates it the same way.
- Every schema change is a migration with a test. Name constraints consistently, declare delete behaviour on foreign keys, and index what queries filter and sort by.

## Transactions

- Whoever opens a session commits it. A service never commits or rolls back; it flushes when it needs a generated value or a constraint error early.
- The request's session commits when the request succeeds and rolls back when it raises, so one request is one transaction.
- Code that opens its own session, such as a script, a background job or an agent tool, commits it once after its last write.
- Commit before streaming a response, so no transaction stays open while it runs.
- A write that must survive a failed request commits explicitly, and is allowlisted in the test that guards this rule.

## Safety

- Limit request body sizes at the app and raise the limit only on the routes that need it.
- Run CPU-bound work such as password hashing off the event loop.
- Send email and other side effects after the response, and never let a failed send break the request.
- Escape everything rendered into HTML.
- Read settings through the settings classes, as `configuration.md` describes.

## Quality

- Type everything. The type checkers and the linter pass with no suppressions beyond the existing ones.
- Tests mirror the source layout and name the behaviour they prove. Use a real database, and fake only what is outside the process.
- Run the suite with `bash scripts/test.sh`, never `pytest` directly.
- The chat agent follows `agentic-design.md`.
