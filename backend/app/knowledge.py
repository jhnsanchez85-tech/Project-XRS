"""RDF evidence access: fixed query, no user SPARQL or remote fetches."""
from pathlib import Path
from rdflib import Graph, URIRef


def public_evidence(path: Path, subject: str) -> list[dict[str, str]]:
    # This file must be a reviewed public projection, never the expert annotation graph.
    graph = Graph()
    graph.parse(path, format='turtle')
    return [{'predicate': str(p), 'object': str(o)} for p, o in graph.predicate_objects(URIRef(subject))]
