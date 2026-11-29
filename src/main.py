import sys


def use_system_certificates() -> bool:
    """Verify HTTPS with the operating system's certificate store (macOS Keychain / Windows).

    Python from python.org on macOS ships without root certificates, and corporate
    networks often inspect TLS with their own root CA. Both make downloads fail with
    CERTIFICATE_VERIFY_FAILED (including the first-run download of the Flet window).
    truststore makes Python trust exactly what the operating system trusts.
    """
    if sys.platform not in ("darwin", "win32"):
        return False
    try:
        import truststore

        truststore.inject_into_ssl()
        return True
    except Exception:  # noqa: BLE001 - fall back to Python's default certificates
        return False


use_system_certificates()

import flet as ft  # noqa: E402 - must come after the certificate setup

from profesor.ui.app import main  # noqa: E402

if __name__ == "__main__":
    ft.run(main)
