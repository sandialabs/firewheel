"""Helpers for turning user model component specs into objects."""

import copy
from typing import Any, TypeAlias
from dataclasses import field, dataclass
from collections.abc import Mapping, Iterable

from firewheel.control.model_component import ModelComponent

PluginArguments: TypeAlias = dict[str, Any]


class ModelComponentSpecError(ValueError):
    """Raised when a model component specification string is malformed."""


@dataclass(frozen=True)
class ModelComponentSpec:
    """A model component request with plugin arguments."""

    name: str
    plugin_args: PluginArguments = field(default_factory=dict)

    @classmethod
    def from_args(
        cls,
        name: str,
        positional: Iterable[str] | None = None,
        keyword: Mapping[str, Any] | None = None,
    ) -> "ModelComponentSpec":
        """Build a model component request from app-style argument blocks.

        Args:
            name (str): Model component name.
            positional (Iterable[str] | None): Positional plugin arguments.
            keyword (Mapping[str, Any] | None): Keyword plugin arguments.

        Returns:
            ModelComponentSpec: Model component request using FIREWHEEL's plugin
            argument convention.

        Raises:
            ModelComponentSpecError: If a keyword argument has an empty name,
                which is reserved for positional arguments.
        """
        plugin_args: PluginArguments = dict(keyword or {})
        if "" in plugin_args:
            raise ModelComponentSpecError(
                f"Keyword plugin arguments for {name!r} must have a non-empty name."
            )
        if positional:
            plugin_args[""] = list(positional)
        return cls(name=name, plugin_args=plugin_args)

    def describe(self) -> dict[str, Any]:
        """Return a description of this model component request.

        The returned mapping is a deep copy, so callers may modify it freely.
        """
        return {"name": self.name, "plugin_args": copy.deepcopy(self.plugin_args)}


ModelComponentInput: TypeAlias = str | ModelComponentSpec


def parse_model_component_spec(spec: str) -> ModelComponentSpec:
    """Parse a CLI-style model component specification.

    A spec is a model component name followed by zero or more colon-separated
    plugin arguments: ``mc``, ``mc:value``, ``mc:key=value``, or a mix such as
    ``mc:value1:value2:key=value``. Arguments without ``=`` are positional and
    keep their order; arguments with ``=`` are keyword arguments.

    The following are rejected rather than silently reinterpreted:

    * an empty model component name (``:value``),
    * an empty argument (``mc:``, ``mc::value``),
    * a keyword argument with an empty name (``mc:=value``),
    * the same keyword given more than once (``mc:key=1:key=2``), and
    * more than one ``=`` in an argument (``mc:key=a=b``).

    Because ``:`` separates arguments, values cannot contain ``:``. Library
    callers that need such values should construct a :class:`ModelComponentSpec`
    directly instead of parsing a string.

    Args:
        spec (str): Model component spec string.

    Returns:
        ModelComponentSpec: Parsed name and plugin arguments.

    Raises:
        ModelComponentSpecError: If the spec is malformed as described above.
    """
    name, *args = spec.split(":")
    if not name:
        raise ModelComponentSpecError(
            f"Missing model component name in model component spec {spec!r}."
        )

    plugin_args: PluginArguments = {}
    positional_args: list[str] = []

    for arg in args:
        if not arg:
            raise ModelComponentSpecError(
                f"Empty argument in model component spec {spec!r}. Plugin "
                "argument values cannot contain ':'."
            )

        key, has_equals, value = arg.partition("=")
        if not has_equals:
            positional_args.append(arg)
            continue

        if "=" in value:
            raise ModelComponentSpecError(
                f"Malformed argument {arg!r} in model component spec {spec!r}."
            )
        if not key:
            raise ModelComponentSpecError(
                f"Keyword argument {arg!r} in model component spec {spec!r} "
                "has an empty name."
            )
        if key in plugin_args:
            raise ModelComponentSpecError(
                f"Keyword argument {key!r} is given more than once in model "
                f"component spec {spec!r}."
            )
        plugin_args[key] = value

    if positional_args:
        plugin_args[""] = positional_args

    return ModelComponentSpec(name=name, plugin_args=plugin_args)


def build_model_components(
    specs: Iterable[ModelComponentInput],
    repository_db: Any = None,
    install_mcs: bool | None = False,
) -> list[ModelComponent]:
    """Build ``ModelComponent`` objects from model component specs.

    Every input produces a new ``ModelComponent``, so building never shares or
    mutates a caller-owned component. Already-built ``ModelComponent`` objects
    are not accepted; describe them with a :class:`ModelComponentSpec` instead.

    Args:
        specs (Iterable[ModelComponentInput]): Spec strings (see
            :func:`parse_model_component_spec`) or :class:`ModelComponentSpec`
            objects.
        repository_db (Any): Repository database used to resolve components.
        install_mcs (bool | None): Whether to install resolved components.

    Returns:
        list[ModelComponent]: One new model component per input, in order.

    Raises:
        TypeError: If an input is not a string or ``ModelComponentSpec``.
    """
    components: list[ModelComponent] = []

    for spec in specs:
        if isinstance(spec, str):
            parsed = parse_model_component_spec(spec)
        elif isinstance(spec, ModelComponentSpec):
            parsed = spec
        else:
            raise TypeError(
                "model component specs must be strings or ModelComponentSpec "
                f"instances, not {type(spec).__name__}"
            )

        components.append(
            ModelComponent(
                name=parsed.name,
                repository_db=repository_db,
                arguments={"plugin": copy.deepcopy(parsed.plugin_args)},
                install=install_mcs,
            )
        )

    return components
