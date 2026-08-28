#!/usr/bin/env python3

import ast
import operator

from .tool import tool


_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _safe_eval(node: ast.AST) -> int | float:
    if isinstance(node, ast.Expression):
        return _safe_eval(node.body)

    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value

    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
        left = _safe_eval(node.left)
        right = _safe_eval(node.right)
        return _BINARY_OPERATORS[type(node.op)](left, right)

    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        operand = _safe_eval(node.operand)
        return _UNARY_OPERATORS[type(node.op)](operand)

    raise ValueError("仅支持数字和 + - * / // % ** () 运算")


@tool
def calculate(expression: str) -> str:
    """计算数学表达式。

    仅支持数字和基本数学运算符，不支持函数调用、变量、属性访问或导入。

    Args:
        expression: 数学表达式，例如 2+3*4。
    """
    tree = ast.parse(expression, mode="eval")
    result = _safe_eval(tree)
    return f"计算结果：{result}"
