#!/bin/bash
# Profesor de Lenguas - lanzador para macOS.
# Uso: doble clic en este archivo (o en Terminal: bash abrir-mac.command).
# La primera vez instala lo necesario (2-5 minutos); las siguientes abre la app directamente.
# Registro de la ultima ejecucion: ~/.profesor-de-lenguas/launcher.log

cd "$(dirname "$0")" || exit 1

LOG_DIR="$HOME/.profesor-de-lenguas"
LOG="$LOG_DIR/launcher.log"
mkdir -p "$LOG_DIR"
exec > >(tee "$LOG") 2>&1

pause_and_exit() {
    echo ""
    echo "Registro guardado en: $LOG"
    read -r -p "Presiona Enter para cerrar esta ventana..." _
    exit "${1:-1}"
}

echo "=== Profesor de Lenguas - $(date) ==="
echo "macOS $(sw_vers -productVersion 2>/dev/null) - $(uname -m)"

# 1. Buscar Python 3.10 o superior
PY=""
for c in python3.14 python3.13 python3.12 python3.11 python3.10 \
         /Library/Frameworks/Python.framework/Versions/3.14/bin/python3 \
         /Library/Frameworks/Python.framework/Versions/3.13/bin/python3 \
         /Library/Frameworks/Python.framework/Versions/3.12/bin/python3 \
         /Library/Frameworks/Python.framework/Versions/3.11/bin/python3 \
         /opt/homebrew/bin/python3 /usr/local/bin/python3 python3; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
        PY="$(command -v "$c")"
        break
    fi
done

if [ -z "$PY" ]; then
    echo ""
    echo "ERROR: no se encontro Python 3.10 o superior."
    echo "Instala Python desde https://www.python.org/downloads/macos/ y vuelve a abrir este archivo."
    open "https://www.python.org/downloads/macos/" 2>/dev/null
    pause_and_exit 1
fi
echo "Python: $PY ($("$PY" --version 2>&1))"

# 2. Entorno aislado de la app (.venv)
if [ ! -x .venv/bin/python ] || ! .venv/bin/python -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
    echo "Creando el entorno de la app..."
    "$PY" -m venv --clear .venv || { echo "ERROR: no se pudo crear el entorno."; pause_and_exit 1; }
    rm -f .venv/.installed
fi

# 3. Dependencias (solo la primera vez o si cambio pyproject.toml)
if [ ! -f .venv/.installed ] || [ pyproject.toml -nt .venv/.installed ] || \
   ! .venv/bin/python -c "import flet, flet_desktop, flet_audio, flet_audio_recorder, anthropic, edge_tts" 2>/dev/null; then
    echo "Instalando componentes (puede tardar unos minutos)..."
    .venv/bin/python -m pip install --upgrade pip || { echo "ERROR: no se pudo actualizar pip."; pause_and_exit 1; }
    .venv/bin/python -m pip install -e . "flet-desktop==1.1.4" || { echo "ERROR: fallo la instalacion de componentes (revisa tu conexion a internet)."; pause_and_exit 1; }
    touch .venv/.installed
fi

# 4. Certificados HTTPS: la app usa el Llavero de macOS (truststore); como respaldo,
#    se indica a Python el paquete de certificados de certifi (equivale a
#    "Install Certificates.command" de python.org, sin necesitar ese archivo).
CERT_FILE="$(.venv/bin/python -m certifi 2>/dev/null)"
if [ -n "$CERT_FILE" ] && [ -f "$CERT_FILE" ]; then
    export SSL_CERT_FILE="$CERT_FILE"
    echo "Certificados: $CERT_FILE"
fi

# 5. Abrir la app
if [ -n "$PROFESOR_NO_LAUNCH" ]; then
    echo "Instalacion verificada (modo prueba: no se abre la ventana)."
    exit 0
fi
echo "Abriendo Profesor de Lenguas... (la primera vez descarga la ventana de la app, ~1 minuto)"
.venv/bin/python src/main.py
status=$?
if [ $status -ne 0 ]; then
    echo ""
    echo "La app se cerro con un error (codigo $status)."
    pause_and_exit $status
fi
