import os

import debugpy

os.environ["PYDEVD_DISABLE_FILE_VALIDATION"] = "1"

try:
    # Path mappings are configured in .vscode/launch.json:
    #   lambda/auth  ->  /var/task   (for debug_auth config)
    #   lambda/proxy ->  /var/task   (for debug_proxy config)
    #
    # VSCode must be listening BEFORE running make sam-debug-vscode.
    # The Lambda container connects OUT to VSCode — no port publishing needed.
    # This is the workaround for https://github.com/aws/aws-sam-cli/issues/6546.

    port = int(os.environ['DEBUG_PORT'])
    debugpy.connect(('host.docker.internal', port))
    print(f"VSCode debugger connected on port {port}.")
except Exception as e:
    print(f"Debugger skip (port {os.environ.get('DEBUG_PORT', '?')}): {e} — start the VSCode listen config before sam-debug-vscode")
