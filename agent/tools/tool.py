#!/usr/bin/env python3

import inspect
import json
from functools import wraps
from typing import Any, Callable


_TOOL_MAP: dict[str, Callable[..., str]] = {}
_TOOL_DESCRIPTIONS: dict[str, str] = {}
_TOOL_PARAM_DESCRIPTIONS: dict[str, dict[str, str]] = {}

_TYPE_MAP = {
    str: "string",
    int: "integer",
    float: "number",
    bool: "boolean",
}


def _parse_docstring(func: Callable[..., str]) -> tuple[str, dict[str, str]]:
    docstring = inspect.getdoc(func) or ""
    if not docstring:
        return func.__name__, {}

    description_lines = []
    param_descriptions = {}
    current_param = None
    in_args = False

    for line in docstring.splitlines():
        stripped = line.strip()

        if stripped in {"Args:", "Arguments:", "Parameters:"}:
            in_args = True
            current_param = None
            continue

        if not in_args:
            description_lines.append(stripped)
            continue

        if not stripped:
            current_param = None
            continue

        if ":" in stripped:
            name, description = stripped.split(":", 1)
            name = name.strip()
            if name.isidentifier():
                current_param = name
                param_descriptions[name] = description.strip()
                continue

        if current_param:
            param_descriptions[current_param] = (
                f"{param_descriptions[current_param]} {stripped}".strip()
            )

    description = "\n".join(description_lines).strip() or func.__name__
    return description, param_descriptions


def _annotation_schema(annotation: Any) -> dict[str, str]:
    schema_type = _TYPE_MAP.get(annotation, "string")
    return {"type": schema_type}


def _function_parameters(name: str, func: Callable[..., str]) -> dict[str, Any]:
    signature = inspect.signature(func)
    properties = {}
    required = []
    param_descriptions = _TOOL_PARAM_DESCRIPTIONS.get(name, {})

    for param_name, parameter in signature.parameters.items():
        if parameter.kind in (parameter.VAR_POSITIONAL, parameter.VAR_KEYWORD):
            continue

        annotation = parameter.annotation
        if annotation is inspect.Parameter.empty:
            annotation = str

        schema = _annotation_schema(annotation)
        description = param_descriptions.get(param_name)
        if description:
            schema["description"] = description

        if parameter.default is inspect.Parameter.empty:
            required.append(param_name)
        else:
            schema["default"] = parameter.default

        properties[param_name] = schema

    parameters: dict[str, Any] = {
        "type": "object",
        "properties": properties,
    }
    if required:
        parameters["required"] = required
    return parameters


def _openai_tool_schema(name: str, func: Callable[..., str]) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": _TOOL_DESCRIPTIONS[name],
            "parameters": _function_parameters(name, func),
        },
    }


TOOLS: list[dict[str, Any]] = []


def tool(func: Callable[..., str]) -> Callable[..., str]:
    """Register a function as a callable LLM tool."""
    description, param_descriptions = _parse_docstring(func)
    _TOOL_MAP[func.__name__] = func
    _TOOL_DESCRIPTIONS[func.__name__] = description
    _TOOL_PARAM_DESCRIPTIONS[func.__name__] = param_descriptions
    TOOLS.append(_openai_tool_schema(func.__name__, func))

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> str:
        return func(*args, **kwargs)

    return wrapper


def execute_tool(name: str, arguments: dict) -> str:
    """统一执行工具，返回明确标识调用状态和结果的 JSON 字符串。"""
    func = _TOOL_MAP.get(name)
    if not func:
        return json.dumps(
            {
                "success": False,
                "error": {
                    "code": "UNKNOWN_TOOL",
                    "message": f"Unknown tool: {name}",
                },
            },
            ensure_ascii=False,
        )

    try:
        inspect.signature(func).bind(**arguments)
        result = func(**arguments)
        return json.dumps(
            {"success": True, "result": result},
            ensure_ascii=False,
        )
    except TypeError as e:
        return json.dumps(
            {
                "success": False,
                "error": {
                    "code": "INVALID_ARGUMENTS",
                    "message": f"Tool arguments are invalid: {e}",
                },
            },
            ensure_ascii=False,
        )
    except Exception as e:
        return json.dumps(
            {
                "success": False,
                "error": {
                    "code": "EXECUTION_FAILED",
                    "message": f"Tool execution failed: {e}",
                },
            },
            ensure_ascii=False,
        )
