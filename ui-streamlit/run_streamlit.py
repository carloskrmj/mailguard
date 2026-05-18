"""Launcher local para iniciar o Streamlit sem travar no WMI do Windows."""

from __future__ import annotations

import os
import platform
import sys
from pathlib import Path


def _patch_windows_platform_probe() -> None:
    """Evita bloqueio em platform._wmi_query durante o import do Streamlit."""

    if os.name == "nt":
        platform.system = lambda: "Windows"  # type: ignore[assignment]
        platform.platform = lambda *args, **kwargs: "Windows"  # type: ignore[assignment]
        platform.machine = lambda: os.getenv("PROCESSOR_ARCHITECTURE", "AMD64")  # type: ignore[assignment]
        platform.processor = lambda: os.getenv("PROCESSOR_IDENTIFIER", "")  # type: ignore[assignment]
        platform.win32_ver = lambda *args, **kwargs: ("", "", "", "")  # type: ignore[assignment]


def _build_streamlit_args() -> list[str]:
    app_path = Path(__file__).with_name("app.py")
    user_args = sys.argv[1:]
    defaults = [
        "--server.address",
        os.getenv("STREAMLIT_SERVER_ADDRESS", "127.0.0.1" if os.name == "nt" else "0.0.0.0"),
        "--server.port",
        os.getenv("STREAMLIT_SERVER_PORT", "8502" if os.name == "nt" else "8501"),
        "--server.headless",
        "true",
        "--server.fileWatcherType",
        os.getenv("STREAMLIT_SERVER_FILE_WATCHER_TYPE", "none"),
        "--browser.gatherUsageStats",
        "false",
    ]
    return ["streamlit", "run", str(app_path), *defaults, *user_args]


def main() -> None:
    _patch_windows_platform_probe()

    import streamlit.web.cli as stcli

    sys.argv = _build_streamlit_args()
    stcli.main()


if __name__ == "__main__":
    main()
