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

---

## 提灯人 书卷系列

| 卷 | Repo | 说明 |
|:--:|------|------|
| 核心卷 | [five-layer-os](https://github.com/bossman-lab/five-layer-os) | 五层操作系统：AI时代的人类决策框架 |
| 卷1 | [fast-then-slow](https://github.com/bossman-lab/fast-then-slow) | 先快后慢：AI辅助开发的质量工程 |
| 卷2 | [compress-to-understand](https://github.com/bossman-lab/compress-to-understand) | 学透：压缩即理解 |
| 卷3 | [war-and-peace-in-ai](https://github.com/bossman-lab/war-and-peace-in-ai) | AI时代的战争与和平 |
| 工具 | [ai-qc](https://github.com/bossman-lab/ai-qc) | L1-L4验证引擎 |
| 索引 | [lantern-series](https://github.com/bossman-lab/lantern-series) | 全系列索引 |
