---
paths:
  - "backend/src/**/config.py"
  - "backend/.env.example"
  - "backend/tests/test_config*.py"
  - "frontend/src/lib/config.ts"
  - "frontend/tests/config.ts"
  - "infra/**"
  - "scripts/**"
  - "up.sh"
---

# Configuration Rules

## Where a value is defined

- A backend setting and its default are one field on the settings class of its domain (`backend/src/<domain>/config.py`). Backend code reads settings through that class, not `os.environ`.
- A frontend setting and its default are one constant in `frontend/src/lib/config.ts`. The frontend has no env file.
- `backend/.env` is the only env file, created from `backend/.env.example`. It holds what has no default, such as secrets, and local overrides. Compose reads it too, so it also holds the variables only the infrastructure uses.
- A value fixed by how the stack is wired, such as the address one service reaches another on, is a literal in the Compose file that wires it.
- The project name is `name` in `infra/docker-compose.yml`. Image tags and scripts derive it.

## How a value reaches a container

- Env files stay out of images. A container gets only the variables Compose lists for it, and a deployment sets them on the host.
- The base Compose file passes every backend setting to the backend: `${VAR:?Variable not set}` when the stack must not start without it, `${VAR:-}` otherwise. An empty value falls back to the default in code.
- A setting the stack fixes is not passed through. `FIXED_IN_THE_STACK` in `backend/tests/test_config_contract.py` names them.

## The example file

- `backend/.env.example` lists every variable Compose passes to the backend, and the infrastructure ones.
- A live line sets a value that has no default or differs from it. A commented line shows an optional setting, with its default when it has one.

## Adding a backend setting

1. Add the field, with its default, to the settings class of its domain.
2. Pass it through in the base Compose file.
3. List it in `backend/.env.example`.

`backend/tests/test_config_contract.py` fails when the three disagree.
