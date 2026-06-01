# ai-qc — AI Quality Check

Property-based verification engine replacing traditional assertion tests with **L1–L4 tiered validation**.

## Core Idea

Traditional assertion testing checks "did the output equal this exact value?"
Property-based verification asks "does the output satisfy these **invariant properties**?"

## Architecture

```
ai-qc/
├── QualityCheckPipeline   # Orchestrator — runs checks, maps to risk levels
├── BaseCheck              # Abstract checker with name + risk_level + check()
├── CheckResult            # passed + confidence + detail
├── checks/
│   ├── SchemaMatchCheck       # Field presence & type constraints
│   ├── NoPIILeakCheck         # Email/phone/ID regex detection
│   ├── SelfConsistencyCheck   # N-sample LLM semantic consistency
│   └── BoundaryCrawlCheck     # Edge-case input probing
├── RiskLevel                # L1 (auto-pass) → L4 (mandatory human review)
└── CalibrationTracker       # Track prediction vs. reality
```

## Quick Start

```python
from ai_qc import QualityCheckPipeline
from ai_qc.checks.schema_match import SchemaMatchCheck
from ai_qc.checks.no_pii import NoPIILeakCheck

pipeline = QualityCheckPipeline()
pipeline.add_check(SchemaMatchCheck(expected_fields=["name", "email"]))
pipeline.add_check(NoPIILeakCheck())

result = pipeline.run({"name": "Alice", "email": "alice@example.com"})
print(f"Risk: {result.risk_level}, Passed: {result.all_passed}")
```

## Risk Levels

| Level | Condition                  | Action               |
|-------|----------------------------|----------------------|
| L1    | All passed, conf > 0.95    | Auto-pass            |
| L2    | All passed, conf 0.8–0.95  | Property check pass  |
| L3    | Some failed / conf < 0.8   | Recommend sampling   |
| L4    | Critical check failed      | Mandatory human review|
