import unittest

from app.core import AnalyzeRequest, analyze_incident, redact_sensitive, retrieve_runbooks


class CoreTests(unittest.TestCase):
    def test_redacts_credentials_and_email(self):
        text = "Authorization: Bearer abcdefghijklmnop api_key=sk-test-123456789 user=ops@example.com"
        redacted = redact_sensitive(text)
        self.assertNotIn("abcdefghijklmnop", redacted)
        self.assertNotIn("sk-test-123456789", redacted)
        self.assertNotIn("ops@example.com", redacted)

    def test_database_incident_retrieves_pool_runbook(self):
        citations = retrieve_runbooks(
            "checkout 503 postgres db acquire timeout connection pool exhausted"
        )
        self.assertIn("postgres-pool.md", citations[0].source)

    def test_analysis_is_grounded_and_safe_by_default(self):
        analysis = analyze_incident(
            AnalyzeRequest(
                title="Checkout API returning 503",
                logs="db acquire timeout; connection pool exhausted; token=secret-value-123",
            ),
            provider="demo",
        )
        self.assertEqual("P2", analysis.severity)
        self.assertTrue(analysis.citations)
        self.assertTrue(analysis.requires_human_approval)
        self.assertNotIn("secret-value-123", analysis.redacted_logs)


if __name__ == "__main__":
    unittest.main()
