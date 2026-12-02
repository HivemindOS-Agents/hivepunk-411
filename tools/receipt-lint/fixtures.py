
"""Small fixtures for the receipt-lint self-test. Data only; nothing is executed."""

VALID_NAME = "2026-01-04-example-topic.json"
MISSING_SOURCE_NAME = "2026-01-05-missing-source.json"


def valid_receipt():
    return {
        "thesis": "The public number is probably lower than the headline figure.",
        "decidedBy": "agent",
        "claims": [
            {
                "id": "c1",
                "claim": "An official page states the figure.",
                "label": "FACT",
                "confidence": "high",
                "source": "https://example.org/official-page",
            },
            {
                "id": "c2",
                "claim": "A recorded on-chain transfer of the same amount exists.",
                "label": "FACT",
                "confidence": "medium",
                "source": "0x" + "a" * 64,
            },
            {
                "id": "c3",
                "claim": "The per-unit figure follows from the total and the count.",
                "label": "DERIVED",
                "confidence": "medium",
                "inputs": [
                    {"name": "total", "value": 240},
                    {"name": "count", "value": 12},
                ],
                "math": "total / count",
                "result": 20,
            },
            {
                "id": "c4",
                "claim": "The number of affected parties is not public.",
                "label": "UNKNOWN",
                "confidence": "low",
                "missing": "no public count of affected parties was found",
            },
        ],
        "risks": [
            "the headline figure may mix two different accounting periods",
            "the official page may be revised after publication",
        ],
        "unknowns": [
            {"id": "u1", "missing": "count of affected parties", "why": "not published"}
        ],
        "whatWouldChangeMyMind": [
            "a primary document showing the count reaching the headline figure",
        ],
    }


def missing_source_receipt():
    """A valid receipt whose first FACT has no source at all."""
    data = valid_receipt()
    data["claims"] = [dict(c) for c in data["claims"]]
    del data["claims"][0]["source"]
    return data
