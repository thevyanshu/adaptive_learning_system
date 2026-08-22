"""Graph validation, cycle detection, and topological sorting algorithms for curriculum concepts."""

from collections import defaultdict, deque


class DependencyCycleError(Exception):
    """Raised when a circular prerequisite dependency is detected."""

    def __init__(self, cycle_path: list[str]) -> None:
        self.cycle_path = cycle_path
        cycle_str = " -> ".join(cycle_path)
        super().__init__(f"Invalid prerequisite dependency cycle detected: {cycle_str}")


class MissingConceptError(Exception):
    """Raised when a dependency references an unknown concept."""

    def __init__(self, missing_concept: str, referenced_by: str) -> None:
        self.missing_concept = missing_concept
        self.referenced_by = referenced_by
        super().__init__(
            f"Concept '{referenced_by}' references non-existent prerequisite '{missing_concept}'"
        )


def validate_dag(
    concept_slugs: list[str] | set[str],
    dependencies: list[tuple[str, str]],
) -> list[str]:
    """Validate that dependencies between concepts form a valid Directed Acyclic Graph (DAG).

    Args:
        concept_slugs: Collection of all valid concept slugs.
        dependencies: List of (concept_slug, prerequisite_slug) pairs, meaning
                      `concept_slug` depends on `prerequisite_slug` (prerequisite -> concept).

    Returns:
        A list of concept slugs in valid topological order (prerequisites appear before dependents).

    Raises:
        MissingConceptError: If a dependency references a concept not in `concept_slugs`.
        DependencyCycleError: If a cycle is detected in the dependency graph.
    """
    valid_concepts = set(concept_slugs)

    # In-degree of each concept: number of prerequisites it still needs
    in_degree: dict[str, int] = dict.fromkeys(valid_concepts, 0)
    # Adjacency list: prerequisite -> list of dependent concepts
    adj: dict[str, list[str]] = defaultdict(list)
    # Reverse adjacency for cycle extraction: concept -> list of prerequisites
    prereqs_of: dict[str, list[str]] = defaultdict(list)

    for concept, prerequisite in dependencies:
        if concept not in valid_concepts:
            raise MissingConceptError(missing_concept=concept, referenced_by="dependencies")
        if prerequisite not in valid_concepts:
            raise MissingConceptError(missing_concept=prerequisite, referenced_by=concept)
        if concept == prerequisite:
            raise DependencyCycleError(cycle_path=[concept, concept])

        adj[prerequisite].append(concept)
        prereqs_of[concept].append(prerequisite)
        in_degree[concept] += 1

    # Kahn's algorithm for topological sorting
    queue: deque[str] = deque([slug for slug, deg in in_degree.items() if deg == 0])
    topological_order: list[str] = []

    while queue:
        current = queue.popleft()
        topological_order.append(current)

        for dependent in adj[current]:
            in_degree[dependent] -= 1
            if in_degree[dependent] == 0:
                queue.append(dependent)

    if len(topological_order) != len(valid_concepts):
        # Find the cycle path for detailed error reporting
        cycle = _find_cycle(valid_concepts, prereqs_of)
        raise DependencyCycleError(cycle_path=cycle)

    return topological_order


def _find_cycle(concepts: set[str], prereqs_of: dict[str, list[str]]) -> list[str]:
    """Extract a representative cycle path using DFS for clear error messages."""
    visited: dict[str, int] = {}  # 0: unvisited, 1: visiting, 2: visited
    parent_map: dict[str, str] = {}
    cycle: list[str] = []

    def dfs(node: str) -> bool:
        visited[node] = 1
        for prereq in prereqs_of.get(node, []):
            if visited.get(prereq, 0) == 1:
                # Cycle found
                cycle.append(prereq)
                curr = node
                while curr != prereq and curr in parent_map:
                    cycle.append(curr)
                    curr = parent_map[curr]
                cycle.append(prereq)
                cycle.reverse()
                return True
            if visited.get(prereq, 0) == 0:
                parent_map[prereq] = node
                if dfs(prereq):
                    return True
        visited[node] = 2
        return False

    for node in concepts:
        if visited.get(node, 0) == 0 and dfs(node):
            return cycle

    return ["<unknown_cycle>"]


def get_transitive_prerequisites(
    concept_slug: str,
    dependency_map: dict[str, set[str]],
) -> set[str]:
    """Return all direct and indirect prerequisites for a given concept.

    Args:
        concept_slug: The concept to inspect.
        dependency_map: Mapping of concept_slug -> set of direct prerequisite slugs.
    """
    all_prereqs: set[str] = set()
    visited: set[str] = set()
    queue = deque(dependency_map.get(concept_slug, set()))

    while queue:
        current = queue.popleft()
        if current not in visited:
            visited.add(current)
            all_prereqs.add(current)
            for indirect_prereq in dependency_map.get(current, set()):
                if indirect_prereq not in visited:
                    queue.append(indirect_prereq)

    return all_prereqs


def get_transitive_dependents(
    concept_slug: str,
    dependents_map: dict[str, set[str]],
) -> set[str]:
    """Return all concepts that directly or indirectly require the given concept.

    Args:
        concept_slug: The prerequisite concept.
        dependents_map: Mapping of concept_slug -> set of concepts that directly depend on it.
    """
    all_dependents: set[str] = set()
    visited: set[str] = set()
    queue = deque(dependents_map.get(concept_slug, set()))

    while queue:
        current = queue.popleft()
        if current not in visited:
            visited.add(current)
            all_dependents.add(current)
            for indirect_dependent in dependents_map.get(current, set()):
                if indirect_dependent not in visited:
                    queue.append(indirect_dependent)

    return all_dependents
