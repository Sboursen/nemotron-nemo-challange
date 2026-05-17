# Procedural Formula-Blind Reasoner

`procedural_formula_blind_reasoner` is the new sibling solver package for the formula-blind procedural trace architecture.

It starts as a separate package so useful pieces can be copied from `procedural_reasoner` and then evolved here without adding runtime imports back into the old solver.

## Current Status

- planning currently lives under `plan/procedural_formula_blind_trace/`
- the copied research note still intentionally references old-solver files under `procedural_reasoner/` where that package remains the design source of truth
- no runtime modules have been copied into this package yet
