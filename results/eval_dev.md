# Evaluation: dev split (30 questions)

Generated 2026-12-25T12:44:58+00:00 on AMD64 Family 23 Model 24 Stepping 1, AuthenticAMD, CPU only. Embedding `BAAI/bge-small-en-v1.5`, reranker `cross-encoder/ms-marco-MiniLM-L-6-v2`, LLM `not run`.

## Retrieval

| Variant | Recall@5 | MRR | Evidence in context | Fully supported: single-hop | Fully supported: multi-hop | Restricted passages exposed | Context tokens (est.) | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|
| dense, no rerank (baseline) | 0.64 | 0.70 | 70% | 88% | 17% | 0 | 715 | 141 | 216 |
| dense | 0.63 | 0.78 | 73% | 88% | 17% | 0 | 724 | 862 | 1103 |
| hybrid | 0.68 | 0.83 | 80% | 100% | 17% | 0 | 725 | 868 | 1095 |
| hybrid + graph | 0.77 | 0.86 | 98% | 100% | 92% | 0 | 776 | 917 | 1232 |

Answerable questions: 20 (8 single-hop, 12 multi-hop). The graph route was taken for 40% of all questions.
Retrieval-confidence gate (rerank score below -3.0): stopped 60% of unanswerable and restricted questions before any LLM call, and wrongly stopped 0% of answerable ones.
Control, restricted questions asked by the security role: 90% of evidence retrieved.

## Answers

Not run: no hosted LLM was configured for this run, so answer correctness, citation precision and LLM-level abstention are not measured here.

## Failures

**dense, no rerank (baseline)** evidence not fully retrieved for 11 question(s): m04 (missing OWN-session-store#full); m06 (missing OWN-fraud-screen#full, OWN-pricing-engine#full, OWN-ranking-model#full, SVC-fraud-screen#dependencies, SVC-pricing-engine#dependencies); m08 (missing OWN-event-bus#full); m11 (missing INC-2011#summary, INC-2028#summary); m12 (missing SVC-ledger-core#technology); m13 (missing OWN-fraud-screen#full); m14 (missing INC-2034#summary, OWN-feature-store#full, POL-release-approval#releases-with-an-affected-dependency, TEAM-data-platform#contacts); m15 (missing INC-2035#summary, OWN-media-store#full, POL-release-approval#releases-with-an-affected-dependency, SVC-product-catalog#dependencies); m20 (missing INC-2036#summary, OWN-ledger-core#full); m22 (missing SVC-pricing-engine#dependencies, SVC-promo-service#dependencies); s06 (missing INC-2018#cause-and-resolution)

**dense** evidence not fully retrieved for 11 question(s): m04 (missing OWN-pricing-engine#full, OWN-session-store#full); m06 (missing OWN-fraud-screen#full, OWN-pricing-engine#full, OWN-ranking-model#full, SVC-pricing-engine#dependencies); m08 (missing OWN-event-bus#full); m11 (missing INC-2028#summary); m12 (missing SVC-ledger-core#technology); m13 (missing OWN-fraud-screen#full); m14 (missing INC-2034#summary, OWN-feature-store#full); m15 (missing INC-2035#summary, OWN-media-store#full); m20 (missing INC-2036#summary, OWN-ledger-core#full); m22 (missing SVC-pricing-engine#dependencies, SVC-promo-service#dependencies); s06 (missing INC-2018#cause-and-resolution)

**hybrid** evidence not fully retrieved for 10 question(s): m04 (missing OWN-session-store#full); m06 (missing OWN-fraud-screen#full, OWN-pricing-engine#full, OWN-ranking-model#full); m08 (missing OWN-event-bus#full); m11 (missing INC-2028#summary); m12 (missing SVC-ledger-core#technology); m13 (missing OWN-fraud-screen#full); m14 (missing INC-2034#summary, OWN-feature-store#full, TEAM-data-platform#contacts); m15 (missing INC-2035#summary, OWN-media-store#full); m20 (missing INC-2036#summary, OWN-ledger-core#full); m22 (missing SVC-pricing-engine#dependencies, SVC-promo-service#dependencies)

**hybrid + graph** evidence not fully retrieved for 1 question(s): m12 (missing SVC-ledger-core#technology)
