"""Patches de runtime para scripts legados executados pelo adapter.

No Windows, Python 3.12 pode travar em platform._wmi_query quando bibliotecas
como OpenAI consultam platform.system(). Os scripts das reguas chamam OpenAI
diretamente, entao o patch precisa entrar antes do import desses scripts.
"""

from __future__ import annotations

import os
import platform


if os.name == "nt":
    platform.system = lambda: "Windows"  # type: ignore[assignment]
    platform.platform = lambda *args, **kwargs: "Windows"  # type: ignore[assignment]
    platform.machine = lambda: os.getenv("PROCESSOR_ARCHITECTURE", "AMD64")  # type: ignore[assignment]
    platform.processor = lambda: os.getenv("PROCESSOR_IDENTIFIER", "")  # type: ignore[assignment]
    platform.win32_ver = lambda *args, **kwargs: ("", "", "", "")  # type: ignore[assignment]
