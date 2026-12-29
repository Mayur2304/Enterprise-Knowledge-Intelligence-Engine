# Evaluation: test split (30 questions)

Generated 2026-12-25T12:55:11+00:00 on AMD64 Family 23 Model 24 Stepping 1, AuthenticAMD, CPU only. Embedding `BAAI/bge-small-en-v1.5`, reranker `cross-encoder/ms-marco-MiniLM-L-6-v2`, LLM `not run`.

## Retrieval

| Variant | Recall@5 | MRR | Evidence in context | Fully supported: single-hop | Fully supported: multi-hop | Restricted passages exposed | Context tokens (est.) | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|
| dense, no rerank (baseline) | 0.66 | 0.72 | 83% | 100% | 33% | 0 | 714 | 108 | 135 |
| dense | 0.61 | 0.79 | 84% | 100% | 25% | 0 | 724 | 796 | 1034 |
| hybrid | 0.61 | 0.78 | 84% | 100% | 25% | 0 | 735 | 722 | 927 |
| hybrid + graph | 0.78 | 0.83 | 97% | 100% | 83% | 0 | 794 | 795 | 1071 |

Answerable questions: 20 (8 single-hop, 12 multi-hop). The graph route was taken for 43% of all questions.
Retrieval-confidence gate (rerank score below -3.0): stopped 90% of unanswerable and restricted questions before any LLM call, and wrongly stopped 0% of answerable ones.
Control, restricted questions asked by the security role: 100% of evidence retrieved.

## Answers

Not run: no hosted LLM was configured for this run, so answer correctness, citation precision and LLM-level abstention are not measured here.

## Failures

**dense, no rerank (baseline)** evidence not fully retrieved for 8 question(s): m02 (missing TEAM-data-platform#contacts); m05 (missing OWN-user-directory#full); m09 (missing OWN-pricing-engine#full, TEAM-growth#contacts); m16 (missing INC-2035#summary, OWN-media-store#full, POL-release-approval#normal-releases, POL-release-approval#releases-with-an-affected-dependency, TEAM-messaging#contacts); m18 (missing INC-2037#summary, POL-release-approval#releases-with-an-affected-dependency); m19 (missing INC-2034#summary, OWN-feature-store#full); m23 (missing SVC-template-renderer#dependencies); m24 (missing SVC-feature-store#dependencies)

**dense** evidence not fully retrieved for 9 question(s): m02 (missing TEAM-data-platform#contacts); m05 (missing OWN-user-directory#full); m09 (missing OWN-pricing-engine#full); m16 (missing INC-2035#summary, OWN-media-store#full, POL-release-approval#normal-releases, POL-release-approval#releases-with-an-affected-dependency, TEAM-messaging#contacts, TEAM-platform-runtime#contacts); m17 (missing TEAM-storefront#contacts); m18 (missing INC-2037#summary); m19 (missing INC-2034#summary, OWN-feature-store#full); m23 (missing SVC-template-renderer#dependencies); m24 (missing SVC-feature-store#dependencies)

**hybrid** evidence not fully retrieved for 9 question(s): m02 (missing TEAM-data-platform#contacts); m05 (missing OWN-user-directory#full); m09 (missing OWN-pricing-engine#full); m16 (missing INC-2035#summary, OWN-media-store#full, POL-release-approval#normal-releases, POL-release-approval#releases-with-an-affected-dependency, TEAM-messaging#contacts, TEAM-platform-runtime#contacts); m17 (missing TEAM-storefront#contacts); m18 (missing INC-2037#summary); m19 (missing INC-2034#summary, OWN-feature-store#full); m23 (missing SVC-template-renderer#dependencies); m24 (missing SVC-feature-store#dependencies)

**hybrid + graph** evidence not fully retrieved for 2 question(s): m16 (missing POL-release-approval#normal-releases, POL-release-approval#releases-with-an-affected-dependency); m18 (missing POL-release-approval#normal-releases, POL-release-approval#releases-with-an-affected-dependency)
