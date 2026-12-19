"""Feature flags da aplicação.

A precedência é: valor explícito da execução, variável de ambiente,
depois application.properties. Sem nenhum dos três, permanece desligada.
"""

from __future__ import annotations

import os
from typing import Optional

_TRUE = {"1", "true", "yes", "on", "sim"}
_FALSE = {"0", "false", "no", "off", "nao", "não"}


def parse_flag(value) -> Optional[bool]:
    """Converte um valor solto em bool. Vazio ou desconhecido vira None."""
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if not text:
        return None
    if text in _TRUE:
        return True
    if text in _FALSE:
        return False
    return None


def orchestration_enabled(explicit=None) -> bool:
    """Diz se esta execução usa workers, parciais e reducer."""
    chosen = parse_flag(explicit)
    if chosen is not None:
        return chosen

    env_value = os.getenv("EXTRATOR_ORQUESTRATION")
    chosen = parse_flag(env_value)
    if chosen is not None:
        return chosen

    from config import get_config

    configured = get_config().get("orchestration.enabled", "false")
    return bool(parse_flag(configured))


def orchestration_workers(default: int = 2) -> int:
    """Quantidade de workers locais quando a flag está ligada."""
    from config import get_config

    raw = get_config().get("orchestration.workers", str(default))
    try:
        count = int(str(raw).strip())
    except (TypeError, ValueError):
        count = default
    return max(1, count)
