"""Render the facts into a corpus on disk: CSV catalog plus Markdown documents with front matter.

Output is deterministic, so regenerating the corpus produces byte-identical files.
"""
import csv
from pathlib import Path

from .facts import INCIDENTS, POLICIES, RUNBOOKS, SERVICES, SUPERSEDED, TEAMS


def _doc(doc_id, doc_type, title, sections, *, access="public", version=1, date="2025-12-16", **extra):
    meta = {"doc_id": doc_id, "type": doc_type, "title": title, "access": access, "version": version, "updated": date, **extra}
    front = "\n".join(f"{k}: {v if not isinstance(v, str) else repr(v)}" for k, v in meta.items())
    body = "\n\n".join(f"## {heading}\n\n{text}" for heading, text in sections)
    return f"---\n{front}\n---\n\n# {title}\n\n{body}\n"


def _join(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def render() -> dict[str, str]:
    """Return {relative path: file content}."""
    docs: dict[str, str] = {}

    for key, (name, approver, channel, rotation, focus) in TEAMS.items():
        docs[f"docs/teams/TEAM-{key}.md"] = _doc(f"TEAM-{key}", "team", f"{name} team charter", [
            ("Mission", f"The {name} team looks after {focus}."),
            ("Contacts", f"The release approver for {name} is {approver}. Reach the team in {channel}. On-call rotation: {rotation}."),
        ], team=name)

    for svc, (team, tier, lang, store, purpose, detail, deps) in SERVICES.items():
        dep_text = (f"{svc} calls " + _join([f"{d} {why}" for d, why in deps.items()]) + "."
                    if deps else f"{svc} has no runtime dependencies on other internal services.")
        docs[f"docs/services/SVC-{svc}.md"] = _doc(f"SVC-{svc}", "service", f"{svc} service description", [
            ("Overview", f"{svc} is {purpose}. {detail}"),
            ("Dependencies", dep_text),
            ("Technology", f"{svc} is written in {lang}. Primary datastore: {store}."),
        ], service=svc)
        docs[f"docs/ownership/OWN-{svc}.md"] = _doc(f"OWN-{svc}", "ownership", f"{svc} ownership record", [
            ("Ownership", f"{svc} is owned by the {TEAMS[team][0]} team. It is classified as a tier {tier} service."),
        ], service=svc)

    for svc, books in RUNBOOKS.items():
        for i, (title, symptom, diagnosis, fix, restricted) in enumerate(books, 1):
            docs[f"docs/runbooks/RB-{svc}-{i}.md"] = _doc(f"RB-{svc}-{i}", "runbook", f"{svc} runbook: {title}", [
                ("Symptom", symptom), ("Diagnosis", diagnosis), ("Fix", fix),
            ], access="restricted" if restricted else "public", service=svc)

    for inc, (date, sev, status, title, affected, cause, resolution, follow_up, restricted) in INCIDENTS.items():
        hit = f"The incident started in {affected[0]}"
        hit += f" and also affected {_join(affected[1:])}." if affected[1:] else "; no other service was affected."
        docs[f"docs/incidents/{inc}.md"] = _doc(inc, "incident", f"{inc}: {title}", [
            ("Summary", f"{inc} was opened on {date} with severity {sev}. Status: {status}. {hit}"),
            ("Cause and resolution", f"{cause} {resolution}"),
            ("Follow-up", follow_up),
        ], access="restricted" if restricted else "public", date=date)

    for pol, (title, sections, restricted) in POLICIES.items():
        docs[f"docs/policies/{pol}.md"] = _doc(pol, "policy", title, sections, access="restricted" if restricted else "public")

    # The current file becomes version 2 and the older text is kept next to it as version 1.
    for doc_id, (new, old) in SUPERSEDED.items():
        path = next(p for p in docs if p.endswith(f"/{doc_id}.md"))
        current = docs[path]
        if new not in current:
            raise ValueError(f"{doc_id}: superseded text not found")
        docs[path] = current.replace("\nversion: 1\n", "\nversion: 2\n")
        docs[path.replace(".md", ".v1.md")] = current.replace(new, old)
    return docs


def write_corpus(data_dir: Path) -> int:
    docs = render()
    for folder in (data_dir / "docs").glob("*"):
        for stale in folder.glob("*.md"):
            if stale.relative_to(data_dir).as_posix() not in docs:
                stale.unlink()
    for rel, text in docs.items():
        path = data_dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

    catalog = data_dir / "catalog"
    catalog.mkdir(parents=True, exist_ok=True)

    def write_csv(name, header, rows):
        with open(catalog / name, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(rows)

    write_csv("teams.csv", ["team_id", "name"], [(k, v[0]) for k, v in TEAMS.items()])
    write_csv("services.csv", ["service", "team_id", "tier"], [(k, v[0], v[1]) for k, v in SERVICES.items()])
    write_csv("dependencies.csv", ["service", "depends_on"], [(k, d) for k, v in SERVICES.items() for d in v[6]])
    return len(docs)
