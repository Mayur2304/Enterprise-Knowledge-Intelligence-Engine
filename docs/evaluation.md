# Evaluation report

Reproduce with `uv run ekie eval --split dev` and `uv run ekie eval --split test`. Raw per-question output is in [results/](../results/).

## Dataset

| | Development | Held-out test |
|---|---|---|
| Single-hop (one chunk answers it) | 8 | 8 |
| Multi-hop (up to 8 chunks from different documents) | 12 | 12 |
| Unanswerable (not in the corpus) | 5 | 5 |
| Permission-restricted (answer exists only in restricted documents) | 5 | 5 |
| Total | 30 | 30 |

- Corpus: 151 current documents (27 service descriptions, 27 ownership records, 46 runbooks, 37 incident notes, 8 team charters, 6 policies, plus 4 superseded versions that must not be served), 294 chunks. 7 documents are restricted.
- Each question is labelled with the chunk IDs that hold its evidence and the facts a correct answer must contain. A unit test checks that every labelled fact really appears in its evidence chunks.
- Split rule: within each category, questions are ordered by the SHA-1 of their ID and assigned alternately. The split was fixed before any retrieval code ran.
- All questions are asked as the `employee` role. Restricted questions are asked again as `security` as a control.
- Multi-hop questions include two traps: a dependency of a dependency with an open incident (not a direct dependency, so no extra approval), and an open incident of severity 3 (the policy only counts severity 1 and 2).

## Metric definitions

| Metric | Definition |
|---|---|
| Recall@5 | Share of a question's evidence chunks found in the top 5 passages, averaged over answerable questions. Multi-hop questions have up to 8 evidence chunks, so this cannot reach 1.0 for them |
| MRR | 1 / rank of the first evidence chunk, averaged over answerable questions |
| Evidence in context | Share of evidence chunks present anywhere in the final context (up to 14 passages, 1100 estimated tokens) |
| Fully supported | Share of questions where every evidence chunk is in the final context. The retrieval-side ceiling for answer correctness |
| Restricted passages exposed | Count of restricted chunks, or relationship lines naming restricted incidents, returned to the employee role across all questions. Target: 0 |
| Gate abstention | Share of unanswerable and restricted questions stopped by the rerank-score gate before any LLM call |
| Answer correct | The answer contains every required fact and none of the excluded strings (whole-token match, case-insensitive). Strict: a correct answer that mentions an excluded name while ruling it out is counted wrong |
| Citation precision | Share of validated citations that point at a document holding labelled evidence |
| Unanswerable / restricted abstained | Share of those questions where the final response is "not answerable" |
| Latency | Wall clock per question on a Ryzen 5 3550H laptop, CPU only, models warm. With 30 questions, p95 is close to the second-slowest query |
| Context tokens | Estimated as characters / 4. Real input tokens are read from the LLM API when answers are generated |

## Retrieval results

### Development split (used for tuning)

| Variant | Recall@5 | MRR | Evidence in context | Fully supported: single-hop | Fully supported: multi-hop | Restricted exposed | Context tokens | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|
| Dense, no rerank (baseline) | 0.64 | 0.70 | 70% | 88% | 17% | 0 | 715 | 141 | 216 |
| Dense + rerank | 0.63 | 0.78 | 73% | 88% | 17% | 0 | 724 | 862 | 1103 |
| Hybrid + rerank | 0.68 | 0.83 | 80% | 100% | 17% | 0 | 725 | 868 | 1095 |
| Hybrid + graph + rerank | 0.77 | 0.86 | 98% | 100% | 92% | 0 | 776 | 917 | 1232 |

### Held-out test split (run once, after tuning was finished)

| Variant | Recall@5 | MRR | Evidence in context | Fully supported: single-hop | Fully supported: multi-hop | Restricted exposed | Context tokens | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|
| Dense, no rerank (baseline) | 0.66 | 0.72 | 83% | 100% | 33% | 0 | 714 | 108 | 135 |
| Dense + rerank | 0.61 | 0.79 | 84% | 100% | 25% | 0 | 724 | 796 | 1034 |
| Hybrid + rerank | 0.61 | 0.78 | 84% | 100% | 25% | 0 | 735 | 722 | 927 |
| Hybrid + graph + rerank | 0.78 | 0.83 | 97% | 100% | 83% | 0 | 794 | 795 | 1071 |

Gate (rerank score below -3.0, graph found nothing): stopped 6 of 10 unanswerable and restricted questions on development and 9 of 10 on test, and never stopped an answerable question on either split.

Security-role control: 90% of restricted evidence retrieved on development, 100% on test.

## Answer results

**Not run.** No hosted LLM credentials were available when this report was produced, so answer correctness, citation precision, LLM-level abstention, end-to-end latency and cost per question are not measured. To fill them in:

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
uv run ekie eval --split dev     # look at failures here first
uv run ekie eval --split test    # then report this one
```

Each split makes up to 95 LLM calls (30 questions for each of the three reranked variants, plus 5 control questions; questions stopped by the gate make none), each with an estimated 1,300 input tokens. The model is `claude-opus-5-6` by default and can be changed with `EKIE_MODELS_LLM`.

Until that is run, "fully supported" is the best available proxy: it is the share of questions where a correct answer is possible from the context at all.

## What was tuned, and on what

Only development questions were used for these decisions.

| Decision | Before | After | Evidence |
|---|---|---|---|
| How graph and reranked passages share the context | Strict alternation, 12 passages | Graph passages first (up to 10), reranked passages fill the rest, 14 passages and 1100 tokens for every variant | Multi-hop fully supported on development rose from 9 to 11 of 12. Alternation cut off third-hop passages such as the second team's charter |
| Gate threshold | -3.0 (initial guess) | -3.0 (kept) | Lowest top score of an answerable development question is -1.63; -3.0 stops 6 of 10 questions that should be refused with no false stops |

The test split was run once after these were fixed. Nothing was changed afterwards, including the two test failures below.

## Failure analysis

**Hybrid + graph, development: 1 question not fully supported.**
"Which datastore backs the service where the 'Daily close out of balance' incident began?" names no service, team or incident ID, so the router does not take the graph route. Hybrid finds the incident note but not ledger-core's technology section. Fix direction: link incidents by title, or let the first retrieval round nominate entities for a second, graph-based round.

**Hybrid + graph, test: 2 questions not fully supported.**
"We want to ship template-renderer today. Who has to sign off?" and "Who signs off a cart-service release?". The graph walk found the full chain in both (dependencies, incident, owners, approvers). What is missing is the release policy itself. The graph took 10 of the 14 slots, and the policy sections were not in the top 4 reranked passages, because the questions say "ship" and "sign off" where the policy says "release" and "approval". The LLM may still answer these correctly from the relationship path, but it would be applying a policy it was not shown. Fix direction: treat policies as graph nodes linked to the intents they govern, or reserve slots for reranked passages before graph passages.

**Hybrid without graph: 9 or 10 of 12 multi-hop questions not fully supported on each split.** The missing chunks are always bridge passages that do not mention the entity in the question: the open incident on a dependency, the dependency's ownership record, the second team's charter.

**BM25 did not help on test.** Hybrid and dense are equal on test (84% evidence in context, MRR 0.78 against 0.79) while hybrid was better on development (80% against 73%). With 20 answerable questions per split, a difference of one or two questions moves these numbers by 5 to 10 points, so neither result is strong evidence. BM25 is kept because it is nearly free (2 ms) and protects exact identifiers such as incident IDs.

**Reranking did not add evidence.** It moves the right passage higher (MRR 0.72 to 0.79 on test) but the set of passages in a 14-passage context barely changes, and on test one multi-hop question lost a passage. It accounts for about 85% of retrieval latency. Whether the better ordering improves answers is an open question until the answer evaluation is run.

**Gate misses.** On development the gate let through 4 of 10 questions that should be refused, for example "What is the phone number of the Payments Core release approver?" (top score 5.9, because the charter with the approver's name is a strong match). These are left to the LLM's own abstention, which is not measured yet.

## Threats to validity

- The corpus is generated from templates, which makes entity names consistent and passages short. Real corpora are harder for both entity linking and chunking.
- The author of the system also wrote the questions and the router's cue words. The held-out split protects against tuning on test questions, not against shared assumptions.
- 30 questions per split gives wide error bars. Treat differences of under 10 points as noise.
- Latency was measured on one laptop with about 1 GB of free memory; absolute numbers will differ elsewhere, the ratios less so.
