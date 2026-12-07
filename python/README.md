# Plinth Python client

The SDK requires a running Plinth server; the wheel does not include the server.
From a checkout, install with `python -m pip install ./python`.

```python
from plinth import PlinthClient

with PlinthClient(host="127.0.0.1", port=8443) as client:
    print(client.ping())
```

The package also installs the `plinth` command-line client and `plinth-tui`.
Run `plinth --help` for the available commands. The package uses only the
Python standard library and includes the project's MIT license.
