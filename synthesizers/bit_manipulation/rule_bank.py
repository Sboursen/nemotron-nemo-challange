from __future__ import annotations

import hashlib
import random

from .bit_reduce import reduced_bit_formulas
from .byte_simplify import expr_depth as byte_expr_depth, simplify_byte
from .byte_eval import full_output_table
from .config import GenerationConfig
from .dsl import expr_display, sample_rule_expr
from .schema import RuleBundle
from .semantics import bit_signature_256, byte_signature
from .simplify import expr_display as bit_expr_display


def _rule_id(byte_formula: str, signature: str) -> str:
    return hashlib.sha256(f"{byte_formula}|{signature}".encode()).hexdigest()[:12]


def build_rule_bank(config: GenerationConfig) -> list[RuleBundle]:
    rng = random.Random(config.seed)
    bundles: list[RuleBundle] = []
    seen_byte_signatures: set[str] = set()

    attempts = 0
    max_attempts = config.num_rules * 200
    while len(bundles) < config.num_rules and attempts < max_attempts:
        attempts += 1
        sampled_depth = config.sample_depth(rng)
        sampled_expr = sample_rule_expr(rng, sampled_depth)
        expr = simplify_byte(sampled_expr)
        depth = byte_expr_depth(expr)
        if depth == 0:
            continue
        table = full_output_table(expr)
        signature = byte_signature(table)
        if signature in seen_byte_signatures:
            continue

        # Avoid fully constant byte rules in v1.
        if len(set(table)) == 1:
            continue

        bit_exprs = reduced_bit_formulas(expr)
        bit_formulas = tuple(bit_expr_display(x) for x in bit_exprs)
        bit_signatures = tuple(bit_signature_256(x) for x in bit_exprs)
        byte_formula = expr_display(expr)
        sampled_byte_formula = expr_display(sampled_expr)
        rid = _rule_id(byte_formula, signature)

        bundles.append(
            RuleBundle(
                rule_id=rid,
                depth=depth,
                sampled_depth=sampled_depth,
                byte_formula=byte_formula,
                sampled_byte_formula=sampled_byte_formula,
                byte_signature=signature,
                bit_formulas=bit_formulas,
                bit_signatures=bit_signatures,
                output_table=table,
            )
        )
        seen_byte_signatures.add(signature)

    if len(bundles) < config.num_rules:
        raise RuntimeError(
            f"Could only build {len(bundles)} unique rules after {attempts} attempts"
        )

    return bundles
