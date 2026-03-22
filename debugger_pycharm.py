import os

import pydevd_pycharm

os.environ["PYDEVD_DISABLE_FILE_VALIDATION"] = "1"

try:
    # Path mappings must be configured in PyCharm:
    # Run > Edit Configurations > Python Debug Server > Path Mappings
    #   lambda/auth  ->  /var/task   (for AuthFunction)
    #   lambda/proxy ->  /var/task   (for ProxyFunction)
    #
    # SAM mounts each Lambda's CodeUri at /var/task (flattened).
    # So lambda/auth/auth.py becomes /var/task/auth.py inside the container.

    port = int(os.environ['DEBUG_PORT'])
    pydevd_pycharm.settrace(
        'host.docker.internal',
        port=port,
        stdout_to_server=True,
        stderr_to_server=True,
        suspend=False,
        patch_multiprocessing=True,
    )
    print(f"PyCharm debugger attached on port {port}.")
except Exception as e:
    print(f"Debugger skip: {e}")
