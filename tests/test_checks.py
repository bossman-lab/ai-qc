"""Tests for individual checker implementations."""

from __future__ import annotations

from ai_qc.checks.schema_match import SchemaMatchCheck
from ai_qc.checks.no_pii import NoPIILeakCheck
from ai_qc.checks.self_consistency import SelfConsistencyCheck
from ai_qc.checks.boundary_crawl import BoundaryCrawlCheck


# ---------------------------------------------------------------------------
# SchemaMatchCheck tests
# ---------------------------------------------------------------------------

class TestSchemaMatchCheck:
    def test_pass_all_fields_present(self):
        check = SchemaMatchCheck(expected_fields=["name", "email"])
        result = check.check({"name": "Alice", "email": "a@b.com"})
        assert result.passed
        assert result.confidence >= 0.9

    def test_fail_missing_field(self):
        check = SchemaMatchCheck(expected_fields=["name", "email"])
        result = check.check({"name": "Alice"})
        assert not result.passed
        assert "Missing" in result.detail

    def test_fail_wrong_type(self):
        check = SchemaMatchCheck(
            expected_fields=["age"],
            field_types={"age": int},
        )
        result = check.check({"age": "not_an_int"})
        assert not result.passed
        assert "Type" in result.detail

    def test_not_a_dict(self):
        check = SchemaMatchCheck(expected_fields=["x"])
        result = check.check("string")
        assert not result.passed

    def test_optional_fields(self):
        check = SchemaMatchCheck(
            expected_fields=["name"],
            optional_fields=["nickname"],
        )
        result = check.check({"name": "Bob"})
        assert result.passed


# ---------------------------------------------------------------------------
# NoPIILeakCheck tests
# ---------------------------------------------------------------------------

class TestNoPIILeakCheck:
    def test_pass_clean_text(self):
        check = NoPIILeakCheck()
        result = check.check("Hello, this is a clean text without any PII.")
        assert result.passed

    def test_fail_email_detected(self):
        check = NoPIILeakCheck()
        result = check.check("Contact me at test@example.com for details.")
        assert not result.passed
        assert "email" in result.detail.lower()

    def test_fail_phone_detected(self):
        check = NoPIILeakCheck()
        result = check.check("My phone is 138-0013-8000.")
        assert not result.passed
        assert "phone" in result.detail.lower()

    def test_fail_china_id_detected(self):
        check = NoPIILeakCheck()
        result = check.check("ID: 110101199001011234")
        assert not result.passed
        assert "China ID" in result.detail

    def test_fail_ssn_detected(self):
        check = NoPIILeakCheck()
        result = check.check("SSN: 123-45-6789")
        assert not result.passed
        assert "SSN" in result.detail

    def test_enabled_patterns_filter(self):
        check = NoPIILeakCheck(enabled_patterns=["email"])
        result = check.check("Email: a@b.com, Phone: 138-0013-8000")
        assert not result.passed  # email found
        # Only email should be checked
        assert "email" in result.detail.lower()

    def test_whitelist(self):
        check = NoPIILeakCheck()
        result = check.check(
            "test@example.com",
            context={"whitelist": ["test@example.com"]},
        )
        assert result.passed


# ---------------------------------------------------------------------------
# SelfConsistencyCheck tests
# ---------------------------------------------------------------------------

class TestSelfConsistencyCheck:
    def test_no_sampler_fallback(self):
        check = SelfConsistencyCheck()
        result = check.check("output", context={"prompt": "hello"})
        assert result.passed
        assert result.confidence == 1.0

    def test_missing_prompt(self):
        check = SelfConsistencyCheck()
        result = check.check("output", context={})
        assert not result.passed

    def test_consistent_samples(self):
        def sampler(prompt):
            return ["the sky is blue and clear", "the sky is blue and clear today"]
        check = SelfConsistencyCheck(n_samples=2)
        result = check.check("output", context={"prompt": "hello", "llm_sampler": sampler})
        assert result.passed

    def test_inconsistent_samples(self):
        def sampler(prompt):
            return ["The sky is blue.", "Python is a programming language."]
        check = SelfConsistencyCheck(n_samples=2)
        result = check.check(
            "output",
            context={"prompt": "hello", "llm_sampler": sampler, "consistency_threshold": 0.5},
        )
        # These two sentences have very different words
        assert not result.passed or result.confidence < 0.5

    def test_sampler_raises_error(self):
        def sampler(prompt):
            raise RuntimeError("LLM unavailable")
        check = SelfConsistencyCheck()
        result = check.check("output", context={"prompt": "hello", "llm_sampler": sampler})
        assert not result.passed
        assert result.confidence == 0.0

    def test_default_similarity(self):
        check = SelfConsistencyCheck()
        sim = check._default_similarity("cat dog bird", "dog cat fish")
        assert 0.4 < sim < 0.8  # 2/4 overlap = 0.5


# ---------------------------------------------------------------------------
# BoundaryCrawlCheck tests
# ---------------------------------------------------------------------------

class TestBoundaryCrawlCheck:
    def test_pass_normal_input(self):
        check = BoundaryCrawlCheck()
        result = check.check("Normal output here")
        assert result.passed

    def test_error_markers_detected(self):
        check = BoundaryCrawlCheck()
        result = check.check("Error: something went wrong")
        assert not result.passed
        assert "error" in result.detail.lower()

    def test_long_input_detected(self):
        check = BoundaryCrawlCheck(max_input_length=10)
        result = check.check(
            "some output",
            context={"input_text": "x" * 100},
        )
        # Should pass but note the long input
        assert result.passed  # boundary crawl is informative
        # Detail should mention long input
        assert "long input" in result.detail.lower()

    def test_empty_output_non_trivial_input(self):
        check = BoundaryCrawlCheck()
        result = check.check("", context={"input_text": "non-trivial input text"})
        assert not result.passed
