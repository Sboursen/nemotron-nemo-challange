"""Tests for the formula-to-DAG conversion."""

from __future__ import annotations


from procedural_reasoner.dag import build_dag
from procedural_reasoner.formula import parse_formula


class TestBuildDag:
    def test_simple_unary_produces_two_nodes(self) -> None:
        formula = parse_formula("NOT(IN)")
        dag = build_dag(formula)
        # IN leaf + NOT node
        assert len(dag) == 2
        assert dag[0].label == "IN"
        assert dag[1].operator == "NOT"

    def test_stable_numeric_ids(self) -> None:
        formula = parse_formula("NOT(IN)")
        dag1 = build_dag(formula)
        dag2 = build_dag(formula)
        assert [n.node_id for n in dag1] == [n.node_id for n in dag2]

    def test_ids_are_sequential(self) -> None:
        formula = parse_formula("XOR(SHL1(IN),NOT(IN))")
        dag = build_dag(formula)
        ids = [n.node_id for n in dag]
        assert ids == list(range(len(dag)))

    def test_binary_op_has_correct_dependencies(self) -> None:
        formula = parse_formula("XOR(SHL1(IN),NOT(IN))")
        dag = build_dag(formula)
        xor_node = dag[-1]
        assert xor_node.operator == "XOR"
        assert len(xor_node.dependencies) == 2

    def test_nested_formula_topological_order(self) -> None:
        formula = parse_formula("OR(SHR3(IN),XOR(ROTL1(IN),NOT(SHL3(IN))))")
        dag = build_dag(formula)
        # All dependencies come before the node that uses them
        id_set: set[int] = set()
        for node in dag:
            for dep in node.dependencies:
                assert dep in id_set, (
                    f"Node {node.node_id} depends on {dep} not yet seen"
                )
            id_set.add(node.node_id)

    def test_ternary_choice(self) -> None:
        formula = parse_formula("CHOICE(SHL1(IN),SHR1(IN),ROTL2(IN))")
        dag = build_dag(formula)
        choice_node = dag[-1]
        assert choice_node.operator == "CHOICE"
        assert len(choice_node.dependencies) == 3

    def test_infix_xor_dag(self) -> None:
        formula = parse_formula("NOT(IN) XOR SHL1(IN)")
        dag = build_dag(formula)
        xor_node = dag[-1]
        assert xor_node.operator == "XOR"

    def test_shared_in_leaf_is_deduplicated(self) -> None:
        formula = parse_formula("XOR(SHL1(IN),NOT(IN))")
        dag = build_dag(formula)
        in_nodes = [n for n in dag if n.label == "IN"]
        # IN appears multiple times in formula but should be a single DAG node
        assert len(in_nodes) == 1

    def test_ready_nodes_initial(self) -> None:
        formula = parse_formula("XOR(SHL1(IN),NOT(IN))")
        dag = build_dag(formula)
        # After building, nodes with no dependencies (just IN) are ready
        ready = [n for n in dag if not n.dependencies]
        assert len(ready) >= 1
        assert any(n.label == "IN" for n in ready)


class TestDagNodeDisplayLabel:
    def test_display_label_not_set_at_build_time(self) -> None:
        formula = parse_formula("NOT(IN)")
        dag = build_dag(formula)
        for node in dag:
            if node.label != "IN":
                assert node.display_label is None

    def test_display_label_can_be_assigned(self) -> None:
        formula = parse_formula("NOT(IN)")
        dag = build_dag(formula)
        dag[-1].display_label = "Step_A"
        assert dag[-1].display_label == "Step_A"


class TestRealFormulaDags:
    def test_fixture_00066667(self) -> None:
        formula = parse_formula("XOR(SHL1(IN),NOT(SHL7(IN)))")
        dag = build_dag(formula)
        assert dag[-1].operator == "XOR"
        assert len(dag) >= 4  # IN, SHL1, SHL7, NOT, XOR (with IN dedup)

    def test_fixture_fa3cd146(self) -> None:
        formula_str = (
            "AND(NOT(ROTL4(IN)),OR(ROTL1(IN),NOT(SHR3(IN)))) XOR XOR(SHL1(IN),SHR3(IN))"
        )
        formula = parse_formula(formula_str)
        dag = build_dag(formula)
        assert dag[-1].operator == "XOR"
        # Verify topological invariant
        id_set: set[int] = set()
        for node in dag:
            for dep in node.dependencies:
                assert dep in id_set
            id_set.add(node.node_id)
