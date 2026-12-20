from collections import defaultdict
from typing import Any, Callable
import logging

log = logging.getLogger("glycosys.hooks")

class HookBus:
    def __init__(self) -> None:
        self._handlers: dict[str, list[tuple[int, str, Callable[..., Any]]]] = defaultdict(list)

    def register(self, event: str, mod_id: str, fn: Callable[..., Any], priority: int = 50) -> None:
        self._handlers[event].append((priority, mod_id, fn))
        self._handlers[event].sort(key=lambda item: item[0])

    def unregister_mod(self, mod_id: str) -> None:
        for event in list(self._handlers.keys()):
            self._handlers[event] = [h for h in self._handlers[event] if h[1] != mod_id]

    def emit(self, event: str, **payload: Any) -> list[Any]:
        results = []
        for _, mod_id, fn in self._handlers.get(event, []):
            try:
                results.append(fn(**payload))
            except Exception as exc:
                log.error("Hook '%s' failed in mod '%s': %s", event, mod_id, exc)
        return results

