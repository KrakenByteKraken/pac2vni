#!/usr/bin/env bash
# ---- pac2vni launcher: finds a usable Python (3.8+) and runs pac2vni.py ----
# Linux counterpart of pac2vni.bat. All arguments are forwarded unchanged.

# Resolve symlinks, so this can be linked from e.g. ~/.local/bin
SCRIPT="$(dirname -- "$(readlink -f -- "${BASH_SOURCE[0]}")")/pac2vni.py"

for py in python3 python; do
    if "$py" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' >/dev/null 2>&1; then
        exec "$py" "$SCRIPT" "$@"
    fi
done

cat >&2 <<'MSG'

 [ES] No se encontró Python 3.8 o posterior. Instálalo con el gestor de
      paquetes de tu distribución y ejecuta pac2vni.sh de nuevo:
 [EN] No Python 3.8+ found. Install it with your distribution's package
      manager and run pac2vni.sh again:

      Debian/Ubuntu:  sudo apt install python3
      Fedora:         sudo dnf install python3
      Arch:           sudo pacman -S python

MSG
exit 1
