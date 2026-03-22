# sam-local-start-debug

Workaround for [aws-sam-cli#6546](https://github.com/aws/aws-sam-cli/issues/6546) — breakpoints not hitting in Python Lambdas when using `sam local start-api`.

This repo contains a minimal two-Lambda SAM project (`auth` + `proxy`) with full debug support for both PyCharm and VSCode/Cursor.

## Why not `sam local start-api --debug-port`?

SAM provides a `--debug-port` flag intended for attaching a debugger to a Lambda container. It does not work reliably for Python with `start-api`, and this approach has several additional limitations:

|                                   | `--debug-port`                                                     | This workaround                                 |
|-----------------------------------|--------------------------------------------------------------------|-------------------------------------------------|
| Breakpoints work with `start-api` | ✗ Broken ([#6546](https://github.com/aws/aws-sam-cli/issues/6546)) | ✓                                               |
| Debug multiple Lambdas at once    | ✗ Only one `--debug-port` per SAM process                          | ✓ Each Lambda connects to its own port          |
| PyCharm support                   | ✗ "Attach to DAP" does not work with Python remote debug           | ✓ Uses native `pydevd_pycharm` protocol         |
| VSCode support                    | ✗ Port not published to host on macOS                              | ✓ Container connects out — no publishing needed |
| Docker port publishing required   | ✓ Required (and broken on macOS)                                   | ✗ Not needed                                    |

**Key insight:** instead of the IDE connecting **in** to the container (which requires SAM to publish the port — broken), we flip the direction: the Lambda container connects **out** to the IDE debug server via
`host.docker.internal`. The IDE listens, the Lambda dials in. This is the same model PyCharm has always used for remote debugging and it works reliably.

## Project structure

```
.
├── lambda/
│   ├── auth/auth.py          # Auth Lambda (stub)
│   └── proxy/proxy.py        # Proxy Lambda (stub)
├── debugger_pycharm.py       # Injected at debug time — connects to PyCharm debug server
├── debugger_vscode.py        # Injected at debug time — connects to VSCode listener
├── env-debug-pycharm.json    # SAM env vars for PyCharm debug session
├── env-debug-vscode.json     # SAM env vars for VSCode debug session
├── template.yaml             # SAM template
├── Pipfile                   # Python dependencies
└── Makefile                  # Dev commands
```

## Setup

### Prerequisites

- [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- Python 3.13+
- `pipenv`

### Create virtual environment

```bash
pip install pipenv
make install       # pipenv install --dev
```

Activate the environment in your IDE:

- **PyCharm**: Preferences → Python Interpreter → Add → Pipenv Environment → select existing
- **VSCode**: `Cmd+Shift+P` → "Python: Select Interpreter" → choose the pipenv virtualenv

## Running locally (no debugger)

```bash
make sam-run
```

Test with curl (the auth Lambda runs automatically as the API Gateway authorizer):

```bash
curl http://127.0.0.1:3000/get -H 'x-api-key: valid-alice'
curl -X POST http://127.0.0.1:3000/post -H 'x-api-key: valid-john' -d '{"hello":"world"}'
```

## Debugging

> **Why this workaround?**
> `sam local start-api` does not correctly forward debug ports to Lambda containers in Python runtimes ([#6546](https://github.com/aws/aws-sam-cli/issues/6546)).
> The fix is to flip the connection direction: the Lambda container connects **out** to the IDE debug server via `host.docker.internal` instead of the IDE connecting in. This works without any port publishing.

### PyCharm

Port assignments:

| Config name       | Port | Lambda        |
|-------------------|------|---------------|
| `sam_debug_auth`  | 6000 | AuthFunction  |
| `sam_debug_proxy` | 6001 | ProxyFunction |

The debug configurations are already saved in `.idea/workspace.xml`. Path mappings are pre-configured:

- `lambda/auth` → `/var/task`
- `lambda/proxy` → `/var/task`

**Steps:**

1. Open the **Run** toolbar and start **both** `sam_debug_auth` and `sam_debug_proxy` in **Debug** mode. PyCharm will show "Waiting for connection..." for each.

2. In a terminal:
   ```bash
   make sam-debug-pycharm
   ```

3. On the first request, each Lambda container starts and connects to its PyCharm debug server. Breakpoints in `lambda/auth/auth.py` and `lambda/proxy/proxy.py` will be hit.

**Note:** The `PyInt_FromLong not found` warning is harmless (Python 3.14 compatibility quirk) and doesn't prevent debugging.

---

### VSCode / Cursor

Port assignments:

| Config name       | Port | Lambda        |
|-------------------|------|---------------|
| `sam_debug_auth`  | 6000 | AuthFunction  |
| `sam_debug_proxy` | 6001 | ProxyFunction |

The debug configurations are already saved in `.vscode/launch.json`. Path mappings are pre-configured:

- `lambda/auth` → `/var/task`
- `lambda/proxy` → `/var/task`

**Steps:**

1. Open the **Run and Debug** panel (`Cmd+Shift+D`) and start **both** `sam_debug_auth` and `sam_debug_proxy`. VSCode will enter listen mode, waiting for the Lambda to connect.

2. In a terminal:
   ```bash
   make sam-debug-vscode
   ```

3. On the first request, each Lambda container starts and connects to its VSCode listener. Breakpoints in `lambda/auth/auth.py` and `lambda/proxy/proxy.py` will be hit.

---

## How the workaround works

The key files are `debugger_pycharm.py` and `debugger_vscode.py`. They are **not imported by the Lambda handler directly**. Instead, the `make sam-debug-*` targets inject an import at the end of the built handler file after `sam build` completes:

```python
if __import__("os").getenv("DEBUG_PORT"):
    import debugger_pycharm  # or debugger_vscode
```

The debugger module then calls:

- **PyCharm**: `pydevd_pycharm.settrace('host.docker.internal', port=DEBUG_PORT, ...)`
- **VSCode**: `debugpy.connect(('host.docker.internal', DEBUG_PORT))`

`host.docker.internal` is a special hostname that Docker resolves to the host machine's IP, allowing the container to reach the IDE without any published ports.

Debug libraries (`debugpy`, `pydevd-pycharm`) are installed once into `.aws-sam/debug/` and copied into each Lambda build directory by `init-debug`.
