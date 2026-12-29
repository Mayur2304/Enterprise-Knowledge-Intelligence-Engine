from ekie.graph import AFFECTS, DEPENDS_ON, OWNS

EMPLOYEE, SECURITY = {"public"}, {"public", "restricted"}


def test_graph_shape_and_provenance(ingest_report, engine):
    g = engine.retriever.graph
    assert ingest_report["graph_nodes"] == {"team": 8, "service": 27, "incident": 37}
    assert set(ingest_report["graph_edges"]) == {OWNS, DEPENDS_ON, AFFECTS}
    assert ingest_report["provenance_warnings"] == []
    for _, _, data in g.edges(data=True):
        assert data["provenance"] and data["passage"] in engine.retriever.chunks


def test_incident_relations_are_extracted_from_text(engine):
    g = engine.retriever.graph
    edges = {dst: data["role"] for _, dst, data in g.out_edges("incident:INC-2021", data=True)}
    assert edges == {"service:event-bus": "origin", "service:inventory-service": "spread", "service:notification-hub": "spread"}
    assert g.nodes["incident:INC-2036"]["status"] == "Open" and g.nodes["incident:INC-2036"]["severity"] == 1


def test_router(engine):
    route = engine.retriever.graph_retriever.route
    assert route("Who must approve a release of product-catalog right now?", EMPLOYEE).used
    assert route("Which services depend on feature-store?", EMPLOYEE).used
    assert route("Which team owns the service where INC-2021 started?", EMPLOYEE).used
    assert not route("How long do access tokens issued by auth-service stay valid?", EMPLOYEE).used   # entity, no relationship
    assert not route("Who approves releases for the service that issues access tokens?", EMPLOYEE).used  # relationship, no entity
    assert not route("What happened in INC-2031?", EMPLOYEE).seeds   # restricted incident is not linkable for an employee


def test_release_traversal_finds_the_whole_chain(engine):
    res = engine.retriever.graph_retriever.retrieve("pricing-engine has a release planned. Whose approval does it need?", EMPLOYEE)
    for needed in ("SVC-pricing-engine#dependencies", "INC-2034#summary", "OWN-pricing-engine#full", "OWN-feature-store#full",
                   "TEAM-growth#contacts", "TEAM-data-platform#contacts"):
        assert needed in res.passages
    assert len(res.passages) <= engine.s.retrieval.graph_max_passages
    assert any("Open, severity 2" in line for line in res.path_lines(engine.retriever.graph))


def test_dependency_direction(engine):
    retrieve = engine.retriever.graph_retriever.retrieve
    forward = retrieve("Which teams own the services that cart-service depends on?", EMPLOYEE)
    assert {(s.src, s.dst) for s in forward.steps if s.relation == DEPENDS_ON} == {
        ("service:cart-service", "service:session-store"), ("service:cart-service", "service:pricing-engine")}
    backward = retrieve("Which services depend on feature-store?", EMPLOYEE)
    assert {s.src for s in backward.steps if s.relation == DEPENDS_ON} == {"service:fraud-screen", "service:ranking-model", "service:pricing-engine"}


def test_restricted_edges_are_not_traversable_without_access(engine):
    retrieve = engine.retriever.graph_retriever.retrieve
    question = "Which incidents have affected auth-service?"
    assert not any("INC-2030" in s.src for s in retrieve(question, EMPLOYEE).steps)
    assert any("INC-2030" in s.src for s in retrieve(question, SECURITY).steps)
