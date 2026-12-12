"""Stable host-side API for registering trusted native LUMA plugin functions.

This module deliberately does not discover, import, or execute installed plugin packages.
The embedding application must explicitly register trusted callables.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from typing import Any

from .runtime import NativeFunction

PLUGIN_API_VERSION = "1"
_PLUGIN_ID = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
_FUNCTION_NAME = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
_CAPABILITY = re.compile(r"^[a-z][a-z0-9]*(?:[._-][a-z0-9]+)*$")


class PluginHostError(ValueError):
    """Raised when a host plugin registration violates the API contract."""


class PluginPermissionError(PluginHostError):
    """Raised when a registration requests a capability the host did not grant."""


class PluginNamespace:
    """Read-only namespace exposed to LUMA code."""

    __slots__ = ("__values",)

    def __init__(self, values: dict[str, Any]) -> None:
        self.__values = dict(values)

    def luma_property(self, name: str) -> Any:
        try:
            return self.__values[name]
        except KeyError:
            raise AttributeError(name) from None


class PluginHost:
    """Collect trusted host functions and expose them under the LUMA `plugins` namespace.

    Capabilities are host grants, not sandboxing. A registered Python callback executes
    in the host process and must itself be trusted by the embedding application.
    """

    api_version = PLUGIN_API_VERSION

    def __init__(self, *, granted_capabilities: Iterable[str] = ()) -> None:
        if isinstance(granted_capabilities, (str, bytes)):
            raise PluginHostError("granted_capabilities must be an iterable of capability identifiers")
        try:
            self.granted_capabilities = frozenset(granted_capabilities)
        except TypeError as exc:
            raise PluginHostError("granted_capabilities must be an iterable of capability identifiers") from exc
        for capability in self.granted_capabilities:
            if not isinstance(capability, str) or not _CAPABILITY.fullmatch(capability):
                raise PluginHostError(f"Invalid capability identifier: {capability!r}")
        self._plugins: dict[str, dict[str, NativeFunction]] = {}

    def register_function(
        self,
        plugin_id: str,
        name: str,
        callback: Callable[..., Any],
        *,
        minimum: int = 0,
        maximum: int | None = None,
        capability: str | None = None,
    ) -> NativeFunction:
        """Register one trusted callable as plugins.<plugin_id>.<name>."""
        if not isinstance(plugin_id, str) or not _PLUGIN_ID.fullmatch(plugin_id):
            raise PluginHostError(f"Invalid plugin identifier: {plugin_id!r}")
        if not isinstance(name, str) or not _FUNCTION_NAME.fullmatch(name):
            raise PluginHostError(f"Invalid plugin function name: {name!r}")
        if not callable(callback):
            raise PluginHostError("Plugin function callback must be callable")
        if isinstance(minimum, bool) or not isinstance(minimum, int) or minimum < 0:
            raise PluginHostError("minimum must be a non-negative integer")
        if maximum is not None and (
            isinstance(maximum, bool) or not isinstance(maximum, int) or maximum < minimum
        ):
            raise PluginHostError("maximum must be an integer greater than or equal to minimum")
        if capability is not None:
            if not isinstance(capability, str) or not _CAPABILITY.fullmatch(capability):
                raise PluginHostError(f"Invalid capability identifier: {capability!r}")
            if capability not in self.granted_capabilities:
                raise PluginPermissionError(
                    f"Plugin '{plugin_id}' requires capability '{capability}', "
                    "which the host has not granted"
                )
        namespace = self._plugins.get(plugin_id)
        if namespace is not None and name in namespace:
            raise PluginHostError(f"Plugin function '{plugin_id}.{name}' is already registered")
        native = NativeFunction(f"{plugin_id}.{name}", callback, minimum, maximum)
        self._plugins.setdefault(plugin_id, {})[name] = native
        return native

    def namespaces(self) -> PluginNamespace:
        """Return a detached, read-only namespace snapshot for an Interpreter instance."""
        return PluginNamespace({
            plugin_id: PluginNamespace(functions)
            for plugin_id, functions in self._plugins.items()
        })

    def install(self, interpreter: Any) -> None:
        """Install the registered namespace into an Interpreter's global scope."""
        if not hasattr(interpreter, "globals") or not hasattr(interpreter.globals, "define"):
            raise PluginHostError("PluginHost.install expects a LUMA Interpreter")
        interpreter.globals.define("plugins", self.namespaces(), True)
