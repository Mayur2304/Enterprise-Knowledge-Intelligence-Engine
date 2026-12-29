"""Knowledge graph: three entity types (service, team, incident) and three relations.

  team     -OWNS->       service    from catalog/services.csv
  service  -DEPENDS_ON-> service    from catalog/dependencies.csv
  incident -AFFECTS->    service    extracted from incident notes with a rule

Every edge carries provenance: where the relation came from, and the passage that states it in prose.
That passage is what gets "hydrated" into the model's context, and it is also the access-control handle:
an edge is only traversable by a role that may read its passage.
"""
import csv
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import networkx as nx

OWNS, DEPENDS_ON, AFFECTS = "OWNS", "DEPENDS_ON", "AFFECTS"


def service_pattern(name: str) -> str:
    """checkout-api also matches 'checkout api' and 'checkout_api'."""
    return r"(?<![\w-])" + r"[-_ ]?".join(map(re.escape, name.split("-"))) + r"(?![\w-])"


def build_graph(data_dir: Path, chunks: dict[str, dict]) -> tuple[nx.MultiDiGraph, list[str]]:
    """Build the graph and return it with a list of provenance warnings (empty when all edges check out)."""
    g = nx.MultiDiGraph()
    warnings: list[str] = []
    catalog = data_dir / "catalog"

    def rows(name):
        with open(catalog / name, encoding="utf-8", newline="") as fh:
            yield from enumerate(csv.DictReader(fh), start=2)  # row 1 is the header

    def add_edge(src, dst, relation, source, passage, mentions, **attrs):
        chunk = chunks.get(passage)
        if chunk is None:
            warnings.append(f"{relation} {src}->{dst}: passage {passage} is missing")
            access = "public"
        else:
            access = chunk["access"]
            missing = [m for m in mentions if not re.search(m, chunk["text"], re.I)]
            if missing:
                warnings.append(f"{relation} {src}->{dst}: passage {passage} does not state the relation")
        g.add_edge(src, dst, key=relation, relation=relation, provenance=source, passage=passage, access=access, **attrs)

    for _, row in rows("teams.csv"):
        g.add_node(f"team:{row['team_id']}", kind="team", name=row["name"], passage=f"TEAM-{row['team_id']}#contacts")
    for line, row in rows("services.csv"):
        svc = row["service"]
        g.add_node(f"service:{svc}", kind="service", name=svc, tier=int(row["tier"]))
        team_name = g.nodes[f"team:{row['team_id']}"]["name"]
        add_edge(f"team:{row['team_id']}", f"service:{svc}", OWNS, f"catalog/services.csv:{line}",
                 f"OWN-{svc}#full", [service_pattern(svc), re.escape(team_name)])
    for line, row in rows("dependencies.csv"):
        add_edge(f"service:{row['service']}", f"service:{row['depends_on']}", DEPENDS_ON,
                 f"catalog/dependencies.csv:{line}", f"SVC-{row['service']}#dependencies",
                 [service_pattern(row["service"]), service_pattern(row["depends_on"])])

    # Rule-based extraction from incident summaries. The sentence shape is fixed by the incident template:
    # "... severity N. Status: S. The incident started in A and also affected B, C and D."
    services = sorted((n.split(":", 1)[1] for n, d in g.nodes(data=True) if d["kind"] == "service"), key=len, reverse=True)
    for chunk_id, chunk in chunks.items():
        if chunk["doc_type"] != "incident" or chunk["section"] != "Summary":
            continue
        text = chunk["text"]
        severity, status = re.search(r"severity (\d)", text), re.search(r"Status: (\w+)", text)
        started = re.search(r"started in ([\w-]+)", text)
        if not (severity and status and started and started.group(1) in services):
            warnings.append(f"incident extraction failed for {chunk_id}")
            continue
        node = f"incident:{chunk['doc_id']}"
        g.add_node(node, kind="incident", name=chunk["doc_id"], severity=int(severity.group(1)),
                   status=status.group(1), date=chunk.get("date", ""), title=chunk["title"],
                   passage=chunk_id, access=chunk["access"])
        tail = text[started.end():]
        affected = [started.group(1)] + [s for s in services if re.search(service_pattern(s), tail)]
        for i, svc in enumerate(dict.fromkeys(affected)):
            add_edge(node, f"service:{svc}", AFFECTS, "rule:incident-summary", chunk_id,
                     [service_pattern(svc)], role="origin" if i == 0 else "spread")
    return g, warnings


def save_graph(g: nx.MultiDiGraph, path: Path) -> None:
    path.write_text(json.dumps(nx.node_link_data(g, edges="edges"), indent=1, sort_keys=True), encoding="utf-8", newline="\n")


def load_graph(path: Path) -> nx.MultiDiGraph:
    return nx.node_link_graph(json.loads(path.read_text(encoding="utf-8")), edges="edges", multigraph=True, directed=True)


# ---------------------------------------------------------------------------------------------------
# Query-time: entity linking, routing and bounded traversal
# ---------------------------------------------------------------------------------------------------

CUES = {
    "own": r"\b(own(s|ed|er|ers|ing)?|teams?|responsible|runs|contact|channel|reach|on-?call|rotation)\b",
    "dep": r"\b(depend\w*|dependenc\w*|upstream|downstream|rel(y|ies) on|impacted|goes down|blast radius)\b",
    "inc": r"\b(incidents?|outages?|postmortems?)\b",
    "release": r"\b(releas\w*|deploy\w*|ship(ping)?|roll(ing)? ?out|sign(s|ed)?[- ]?off|approv\w*)\b",
    "open": r"\b(open|ongoing|active|current(ly)?|unresolved|right now|at the moment)\b",
    "deep": r"\b(transitive\w*|indirect\w*|through|chain)\b",
    "reverse": r"\b(downstream|impacted|goes down|blast radius|dependents?|consumers?)\b",
}


@dataclass
class Step:
    """One traversed edge, in the direction the traversal walked it."""
    src: str
    relation: str
    dst: str
    passage: str
    source: str
    hop: int
    note: str = ""


@dataclass
class GraphResult:
    used: bool = False
    reason: str = ""
    seeds: list[str] = field(default_factory=list)
    intents: list[str] = field(default_factory=list)
    steps: list[Step] = field(default_factory=list)
    passages: list[str] = field(default_factory=list)   # ordered, most important first
    truncated: bool = False

    def path_lines(self, g: nx.MultiDiGraph) -> list[str]:
        """Readable relationship lines, shown to the model and returned to the caller as the explanation."""
        lines = []
        for s in self.steps:
            a, b = g.nodes[s.src]["name"], g.nodes[s.dst]["name"]
            lines.append(f"{a} -{s.relation}-> {b}" + (f" ({s.note})" if s.note else "") + f" [{s.passage}]")
        return lines


class GraphRetriever:
    def __init__(self, g: nx.MultiDiGraph, max_passages: int, max_nodes: int):
        self.g, self.max_passages, self.max_nodes = g, max_passages, max_nodes
        self.services = sorted((d["name"] for _, d in g.nodes(data=True) if d["kind"] == "service"), key=len, reverse=True)
        self.teams = {n: d["name"] for n, d in g.nodes(data=True) if d["kind"] == "team"}

    # -- entity linking --------------------------------------------------------------------------
    def link(self, query: str, allowed: set[str]) -> list[tuple[str, int]]:
        """Return [(node id, position in the query)] for every entity named in the query."""
        found: dict[str, int] = {}
        masked = query
        for svc in self.services:  # longest first, and mask matches so 'cart-service' cannot also match a shorter name
            m = re.search(service_pattern(svc), masked, re.I)
            if m:
                found[f"service:{svc}"] = m.start()
                masked = masked[:m.start()] + " " * (m.end() - m.start()) + masked[m.end():]
        for node, name in self.teams.items():
            variants = {name, name.replace("&", "and")}
            for v in variants:
                # Team names such as Growth or Messaging are ordinary words, so require the proper-noun
                # spelling, or the word "team" right after it.
                m = re.search(r"\b" + re.escape(v) + r"\b", masked) or re.search(r"\b" + re.escape(v) + r"\s+team\b", masked, re.I)
                if m:
                    found[node] = m.start()
        for m in re.finditer(r"\bINC-\d{4}\b", query, re.I):
            node = f"incident:{m.group(0).upper()}"
            if node in self.g and self.g.nodes[node]["access"] in allowed:
                found[node] = m.start()
        return sorted(found.items(), key=lambda kv: kv[1])

    # -- routing ---------------------------------------------------------------------------------
    def route(self, query: str, allowed: set[str]) -> GraphResult:
        seeds = self.link(query, allowed)
        intents = [name for name, pattern in CUES.items() if re.search(pattern, query, re.I)]
        relational = [i for i in intents if i in ("own", "dep", "inc", "release", "deep")]
        result = GraphResult(seeds=[s for s, _ in seeds], intents=intents)
        if not seeds:
            result.reason = "no known service, team or incident is named in the question"
        elif not relational:
            result.reason = "an entity is named but the question does not ask about a relationship"
        else:
            result.used = True
            result.reason = "entity " + ", ".join(self.g.nodes[s]["name"] for s, _ in seeds) + " with relationship cue " + ", ".join(relational)
        return result

    # -- traversal -------------------------------------------------------------------------------
    def retrieve(self, query: str, allowed: set[str]) -> GraphResult:
        res = self.route(query, allowed)
        if not res.used:
            return res
        g, intents = self.g, set(res.intents)
        release = "release" in intents
        want_own = "own" in intents or release
        want_dep = "dep" in intents or "deep" in intents or release
        want_inc = "inc" in intents or release
        open_only = release or "open" in intents
        depth = 2 if "deep" in intents else 1
        steps: list[Step] = []
        seen_nodes: set[str] = set(res.seeds)

        def visible(data):
            return data["access"] in allowed

        def owner(svc, hop):
            for team, _, data in g.in_edges(svc, keys=False, data=True):
                if data["relation"] == OWNS and visible(data):
                    steps.append(Step(team, OWNS, svc, data["passage"], data["provenance"], hop))
                    seen_nodes.add(team)

        def incidents(svc, hop):
            found = [(inc, data) for inc, _, data in g.in_edges(svc, data=True) if data["relation"] == AFFECTS and visible(data)]
            # Open incidents first, then newest first.
            found.sort(key=lambda x: g.nodes[x[0]]["date"], reverse=True)
            found.sort(key=lambda x: g.nodes[x[0]]["status"] != "Open")
            for inc, data in found:
                n = g.nodes[inc]
                # The summary passage of a resolved incident is skipped when only open ones matter, but the
                # relationship line is kept so the model can see that the list of incidents is complete.
                steps.append(Step(inc, AFFECTS, svc, data["passage"], data["provenance"], hop,
                                  note=f"{n['status']}, severity {n['severity']}, {data['role']}"))
                seen_nodes.add(inc)

        def neighbours(svc, reverse):
            edges = g.in_edges(svc, data=True) if reverse else g.out_edges(svc, data=True)
            for a, b, data in edges:
                if data["relation"] == DEPENDS_ON and visible(data):
                    yield (a if reverse else b), data

        def expand_service(svc, hop, reverse):
            """Walk dependencies breadth-first from one service, collecting owners and incidents on the way."""
            frontier = [(svc, hop)]
            for level in range(depth + 1):
                next_frontier = []
                for node, h in frontier:
                    if want_own:
                        owner(node, h + 1)
                    if want_inc:
                        incidents(node, h + 1)
                    if want_dep and level < depth:
                        for other, data in neighbours(node, reverse):
                            src, dst = (other, node) if reverse else (node, other)
                            steps.append(Step(src, DEPENDS_ON, dst, data["passage"], data["provenance"], h + 1))
                            if other not in seen_nodes and len(seen_nodes) < self.max_nodes:
                                seen_nodes.add(other)
                                next_frontier.append((other, h + 1))
                            elif other not in seen_nodes:
                                res.truncated = True
                frontier = next_frontier

        for seed in res.seeds:
            kind = g.nodes[seed]["kind"]
            if kind == "service":
                # "which services depend on X" walks edges backwards; "what does X depend on" walks forwards.
                name = service_pattern(g.nodes[seed]["name"])
                reverse = bool(re.search(CUES["reverse"], query, re.I) or re.search(r"depend\w*\s+on\s+(the\s+)?" + name, query, re.I))
                expand_service(seed, 0, reverse)
            elif kind == "team":
                for _, svc, data in g.out_edges(seed, data=True):
                    if data["relation"] == OWNS:
                        steps.append(Step(seed, OWNS, svc, data["passage"], data["provenance"], 1))
                        seen_nodes.add(svc)
                        if want_dep or want_inc:
                            saved, want_own = want_own, False
                            expand_service(svc, 1, False)
                            want_own = saved
            elif kind == "incident":
                for _, svc, data in g.out_edges(seed, data=True):
                    if data["relation"] == AFFECTS and visible(data):
                        steps.append(Step(seed, AFFECTS, svc, data["passage"], data["provenance"], 1, note=data["role"]))
                        seen_nodes.add(svc)
                        if want_own or release:
                            owner(svc, 2)

        # De-duplicate steps, keeping the first (shortest) occurrence.
        unique, seen = [], set()
        for s in sorted(steps, key=lambda s: s.hop):
            key = (s.src, s.relation, s.dst)
            if key not in seen:
                seen.add(key)
                unique.append(s)
        res.steps = unique

        # Passages to hydrate, in order of hop distance. Team contact passages follow the ownership edge
        # that reached the team, one hop further out.
        ranked: list[tuple[float, str]] = []
        for s in unique:
            if s.relation == AFFECTS and open_only and g.nodes[s.src]["status"] != "Open" and s.src not in res.seeds:
                continue
            ranked.append((s.hop, s.passage))
            if s.relation == OWNS and (want_own or release):
                ranked.append((s.hop + 1, g.nodes[s.src]["passage"]))
        ordered = list(dict.fromkeys(p for _, p in sorted(ranked, key=lambda x: x[0])))
        if len(ordered) > self.max_passages:
            res.truncated = True
        res.passages = ordered[: self.max_passages]
        return res
