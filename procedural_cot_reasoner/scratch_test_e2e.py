import sys
from procedural_cot_reasoner.core.formula import parse_formula, canonicalize
from procedural_cot_reasoner.core.dag import build_dag
from procedural_cot_reasoner.core.evaluator import Evaluator
from procedural_cot_reasoner.pipeline import Pipeline, StepInput

def main():
    expr = "XOR(CHOICE(SHR_2(IN), IN, NOT(SHR_6(IN))), OR(SHR_2(IN), ROTL_2(IN)))"
    # Actually let's use parse_formula to parse the user's string
    formula = parse_formula("CHOICE(SHR_2(IN), IN, NOT(SHR_6(IN))) XOR OR(SHR_2(IN), ROTL_2(IN))")
    print(f"Canonical: {canonicalize(formula)}")
    
    dag = build_dag(formula)
    print(f"DAG has {len(dag)} nodes")
    
    # Let's generate a trace
    import random
    random.seed(42)
    in_values = [f"{random.randint(0, 255):08b}" for _ in range(8)]
    
    # We need to simulate the step-by-step trace generation
    evaluator = Evaluator(in_values)
    
    # evaluate nodes in order
    for node in dag:
        if node.operator is None:
            continue
        
        args = [dag[dep].label for dep in node.dependencies]
        
        # We need a proper evaluation. Let's just use evaluate_formula for the whole thing to get target out
        # Actually dag nodes aren't formulas directly.
    
    # Let's just do it step by step
    pass

if __name__ == "__main__":
    main()
