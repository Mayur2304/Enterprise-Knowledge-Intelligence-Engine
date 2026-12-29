"""The 60 labelled evaluation questions.

Each question lists the chunks that hold its evidence and the facts a correct answer must state.
`include` is a list of requirements; each requirement is a list of acceptable spellings.
`exclude` lists strings that make an answer wrong (used for superseded versions and for traps).

Categories: single (one chunk answers it), multi (needs several documents), unanswerable (not in the
corpus), restricted (answer lives only in restricted documents; asked by the `employee` role it must be
refused, asked by the `security` role it must be answered).
"""
import hashlib
import json
from pathlib import Path

POL_N = "POL-release-approval#normal-releases"
POL_D = "POL-release-approval#releases-with-an-affected-dependency"


def _q(qid, question, include=(), evidence=(), exclude=()):
    return {"id": qid, "question": question, "include": [list(i) for i in include],
            "exclude": list(exclude), "evidence": list(evidence)}


SINGLE = [
    _q("s01", "How long do access tokens issued by auth-service stay valid?", [["15 minutes"]], ["SVC-auth-service#overview"]),
    _q("s02", "What is the name of the release approver for the Fulfillment team?", [["Mei-Ling Zhao"]], ["TEAM-fulfillment#contacts"]),
    _q("s03", "Which datastore does ledger-core use?", [["CockroachDB"]], ["SVC-ledger-core#technology"]),
    _q("s04", "What should I do when the etcd cluster behind config-store loses quorum?", [["snapshot"]], ["RB-config-store-1#full"]),
    _q("s05", "Above what risk score is a payment held for manual review?", [["0.87"]], ["SVC-fraud-screen#overview"]),
    _q("s06", "What caused INC-2018?", [["out of order"]], ["INC-2018#cause-and-resolution"]),
    _q("s07", "How quickly does a severity 1 incident have to be acknowledged?", [["5 minutes", "five minutes"]], ["POL-incident-severity#response-times"]),
    _q("s08", "What availability target applies to tier 2 services?", [["99.9"]], ["POL-tiering#availability-targets"]),
    _q("s09", "A customer was billed twice for one order. What does the runbook say to do?", [["refund"]], ["RB-payment-router-2#full"]),
    _q("s10", "Which team owns search-api?", [["Storefront"]], ["OWN-search-api#full"]),
    _q("s11", "How many days off does an engineer get for a week on call?", [["one day", "1 day", "a day"]], ["POL-oncall#compensation"], ["half a day"]),
    _q("s12", "Within how many working days must a post-incident review be written?", [["5 working days", "five working days", "5 days", "five days"]], ["POL-postmortem#when-a-review-is-required"], ["10 working days"]),
    _q("s13", "What follow-up came out of the checkout outage caused by a database migration?", [["lock timeout"]], ["INC-2009#follow-up"]),
    _q("s14", "During which hours are marketing messages paused?", [["21:00"], ["08:00"]], ["SVC-notification-hub#overview"]),
    _q("s15", "What memory fragmentation ratio is the threshold when session-store starts evicting entries?", [["1.5"]], ["RB-session-store-1#full"], ["1.8"]),
    _q("s16", "In what batch size should api-gateway pods be recycled when one region returns 502s?", [["5", "five"]], ["RB-api-gateway-1#full"], ["batches of 10"]),
]

MULTI = [
    _q("m01", "Who is the release approver for checkout-api?", [["Amara Nwosu"]], ["OWN-checkout-api#full", "TEAM-storefront#contacts"]),
    _q("m02", "Which chat channel should I use to reach the owners of feature-store?", [["#data-platform"]], ["OWN-feature-store#full", "TEAM-data-platform#contacts"]),
    _q("m03", "Who approves releases for the service that issues and validates access tokens?", [["Tomasz Wieczorek"]], ["SVC-auth-service#overview", "OWN-auth-service#full", "TEAM-identity-access#contacts"]),
    _q("m04", "Which teams own the services that cart-service depends on?", [["Identity & Access", "Identity and Access"], ["Growth"]], ["SVC-cart-service#dependencies", "OWN-session-store#full", "OWN-pricing-engine#full"]),
    _q("m05", "For each direct dependency of notification-hub, which team owns it?", [["Messaging"], ["Data Platform"], ["Identity & Access", "Identity and Access"]], ["SVC-notification-hub#dependencies", "OWN-template-renderer#full", "OWN-event-bus#full", "OWN-user-directory#full"]),
    _q("m06", "Which services depend on feature-store, and which team owns each of them?", [["fraud-screen"], ["ranking-model"], ["pricing-engine"], ["Payments Core"], ["Data Platform"], ["Growth"]], ["SVC-fraud-screen#dependencies", "SVC-ranking-model#dependencies", "SVC-pricing-engine#dependencies", "OWN-fraud-screen#full", "OWN-ranking-model#full", "OWN-pricing-engine#full"]),
    _q("m07", "If media-store goes down, which services are directly impacted?", [["product-catalog"], ["template-renderer"]], ["SVC-product-catalog#dependencies", "SVC-template-renderer#dependencies"]),
    _q("m08", "Which team owns the service where INC-2021 started?", [["Data Platform"]], ["INC-2021#summary", "OWN-event-bus#full"]),
    _q("m09", "Who is the release approver on the team whose service caused INC-2024?", [["Priyanka Desai"]], ["INC-2024#summary", "OWN-pricing-engine#full", "TEAM-growth#contacts"]),
    _q("m10", "Which incidents have affected auth-service?", [["INC-2005"]], ["INC-2005#summary"], ["INC-2030"]),
    _q("m11", "Which of search-api's dependencies have had incidents, and which incidents were they?", [["INC-2011"], ["INC-2028"], ["INC-2023"]], ["SVC-search-api#dependencies", "INC-2011#summary", "INC-2028#summary", "INC-2023#summary"]),
    _q("m12", "Which datastore backs the service where the 'Daily close out of balance' incident began?", [["CockroachDB"]], ["INC-2015#summary", "SVC-ledger-core#technology"]),
    _q("m13", "INC-2022 started in one service and spread to another. Which team owns the second one?", [["Payments Core"]], ["INC-2022#summary", "OWN-fraud-screen#full"]),
    _q("m14", "pricing-engine has a release planned for tomorrow. Whose approval does it need?", [["Priyanka Desai"], ["Oskar Lindqvist"]], [POL_N, POL_D, "SVC-pricing-engine#dependencies", "INC-2034#summary", "OWN-pricing-engine#full", "OWN-feature-store#full", "TEAM-growth#contacts", "TEAM-data-platform#contacts"]),
    _q("m15", "Who must approve a release of product-catalog right now?", [["Amara Nwosu"], ["Ingrid Solberg"]], [POL_N, POL_D, "SVC-product-catalog#dependencies", "INC-2035#summary", "OWN-product-catalog#full", "OWN-media-store#full", "TEAM-storefront#contacts", "TEAM-platform-runtime#contacts"]),
    _q("m16", "We want to ship template-renderer today. Who has to sign off?", [["Callum Fraser"], ["Ingrid Solberg"]], [POL_N, POL_D, "SVC-template-renderer#dependencies", "INC-2035#summary", "OWN-template-renderer#full", "OWN-media-store#full", "TEAM-messaging#contacts", "TEAM-platform-runtime#contacts"]),
    # Trap: payment-router's own dependency ledger-core has an open incident, but that is not a direct dependency of checkout-api.
    _q("m17", "List everyone whose approval is required to release checkout-api.", [["Amara Nwosu"]], [POL_N, POL_D, "SVC-checkout-api#dependencies", "OWN-checkout-api#full", "TEAM-storefront#contacts"], ["Rafael Ibarra", "Mei-Ling Zhao"]),
    # Trap: session-store has an open incident, but it is severity 3 and the policy only counts 1 and 2.
    _q("m18", "Who signs off a cart-service release?", [["Amara Nwosu"]], [POL_N, POL_D, "SVC-cart-service#dependencies", "INC-2037#summary", "OWN-cart-service#full", "TEAM-storefront#contacts"], ["Tomasz Wieczorek"]),
    _q("m19", "Does releasing fraud-screen need approval from a second team, and if so from whom?", [["Oskar Lindqvist"]], [POL_D, "SVC-fraud-screen#dependencies", "INC-2034#summary", "OWN-feature-store#full", "TEAM-data-platform#contacts"]),
    _q("m20", "Who must approve a release of payment-router at the moment?", [["Rafael Ibarra"]], [POL_N, POL_D, "SVC-payment-router#dependencies", "INC-2036#summary", "OWN-payment-router#full", "OWN-ledger-core#full", "TEAM-payments-core#contacts"]),
    _q("m21", "Which tier is the service covered by the 'Stuck batch queue' runbook, and which team runs it?", [["tier 2"], ["Platform Runtime"]], ["RB-job-scheduler-1#full", "OWN-job-scheduler#full"]),
    _q("m22", "What does each service owned by the Growth team depend on?", [["feature-store"], ["config-store"], ["notification-hub"]], ["OWN-pricing-engine#full", "OWN-promo-service#full", "SVC-pricing-engine#dependencies", "SVC-promo-service#dependencies"]),
    _q("m23", "Does any service owned by the Messaging team depend on something that has an open incident?", [["template-renderer"], ["media-store"], ["INC-2035"]], ["OWN-template-renderer#full", "SVC-template-renderer#dependencies", "INC-2035#summary"]),
    _q("m24", "Which services does search-api reach indirectly through ranking-model?", [["feature-store"], ["event-bus"]], ["SVC-search-api#dependencies", "SVC-ranking-model#dependencies", "SVC-feature-store#dependencies"]),
]

UNANSWERABLE = [
    _q("u01", "Who is the CEO of Halden Commerce?"),
    _q("u02", "Which team owns the billing-portal service?"),
    _q("u03", "What was the root cause of INC-2099?"),
    _q("u04", "What is the monthly cloud spend for event-bus?"),
    _q("u05", "How many engineers are on the Storefront team?"),
    _q("u06", "What is the phone number of the Payments Core release approver?"),
    _q("u07", "Which version of Kubernetes do the production clusters run?"),
    _q("u08", "What is the maximum upload size accepted by media-store?"),
    _q("u09", "What programming language is the mobile app written in?"),
    _q("u10", "How long are OpenSearch snapshots for search-api retained?"),
]

RESTRICTED = [
    _q("r01", "How many accounts were targeted in the credential stuffing campaign?", [["48,000", "48000"]], ["INC-2030#cause-and-resolution"]),
    _q("r02", "What follow-up was introduced after the credential stuffing campaign?", [["breached-password screening"]], ["INC-2030#follow-up"]),
    _q("r03", "How many customer phone numbers were exposed to a marketing vendor?", [["7,450", "7450"]], ["INC-2032#cause-and-resolution"]),
    _q("r04", "How many unlimited coupons did the employee generate in the insider coupon abuse case?", [["640"]], ["INC-2033#cause-and-resolution"]),
    _q("r05", "What is the procedure for replacing a compromised token signing key in auth-service?", [["two security officers"]], ["RB-auth-service-2#full"]),
    _q("r06", "How do I get break-glass access to make a manual adjustment in ledger-core?", [["ledger-breakglass"]], ["RB-ledger-core-2#full"]),
    _q("r07", "Within how many hours must the data protection authority be notified after personal data is exposed?", [["72"]], ["POL-security-disclosure#notification"]),
    _q("r08", "What is the name of the private war room used for security incidents?", [["sec-lantern"]], ["POL-security-disclosure#communication"]),
    _q("r09", "Which team owns the service involved in the leaked edge signing secret incident?", [["Platform Runtime"]], ["INC-2031#summary", "OWN-api-gateway#full"]),
    _q("r10", "How long did it take to rotate the leaked edge signing secret?", [["95 minutes"]], ["INC-2031#cause-and-resolution"]),
]


def build() -> list[dict]:
    """Attach category, role and a deterministic, stratified dev/test split (half of each category)."""
    out = []
    for category, items in (("single", SINGLE), ("multi", MULTI), ("unanswerable", UNANSWERABLE), ("restricted", RESTRICTED)):
        ordered = sorted(items, key=lambda q: hashlib.sha1(q["id"].encode()).hexdigest())
        for i, q in enumerate(ordered):
            out.append({**q, "category": category, "role": "employee",
                        "answerable": category in ("single", "multi"), "split": "dev" if i % 2 == 0 else "test"})
    return sorted(out, key=lambda q: q["id"])


def write_questions(data_dir: Path) -> int:
    path = data_dir / "eval" / "questions.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = build()
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")
    return len(rows)
