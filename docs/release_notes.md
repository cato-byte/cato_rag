**Service:** `docker pull ghcr.io/cato-byte/cato_rag`. The README explains how to start it.

**Desktop app:**

| System | File |
|---|---|
| Windows | `.exe`: double-click it. It is not signed, so Windows may ask you to confirm: *More info → Run anyway*. |
| Debian 12+, Ubuntu 24.04+ | `.deb`: `sudo apt install ./FILE.deb`. `dpkg --print-architecture` tells you which one. |
| Any system with Python 3.11+ | `.whl`: `pipx install "./FILE.whl[desktop]"`, then run `cato-rag`. |

The changes are in `CHANGELOG.md`.
