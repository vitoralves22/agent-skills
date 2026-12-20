"""Static indicators and revision deltas. No runtime or schema inference."""
from collections import Counter, defaultdict
import re

LAYERS = {
    "resource": ("resource", "controller", "endpoint"),
    "service": ("service", "usecase"),
    "repository": ("repository", "dao", "store"),
    "entity": ("entity",),
    "mapper": ("mapper",),
    "dto": ("dto", "request", "response"),
    "importer": ("importer",),
    "policy": ("policy", "strategy"),
    "ui": ("component", "page"),
}


def classify(node, prefix):
    parts = node["package"].replace("/", ".").split(".")
    if prefix and parts[:len(prefix)] == prefix:
        parts = parts[len(prefix):]
    parts = [part for part in parts if part]
    node["module"] = parts[0] if parts else "(root)"
    node["layer"] = "other"
    node["layerSource"] = "unknown"
    for part in reversed(parts):
        for layer, names in LAYERS.items():
            if part.lower() in names:
                node.update(layer=layer, layerSource="package")
                return
    for layer, names in LAYERS.items():
        if node["name"].lower().endswith(names):
            node.update(layer=layer, layerSource="name")
            return


def components(graph):
    """Iterative two-pass SCC, including graphs deeper than Python's call limit."""
    inverse = defaultdict(set)
    for source, targets in graph.items():
        for target in targets:
            inverse[target].add(source)
    seen, order = set(), []
    for start in sorted(graph):
        stack = [(start, False)]
        while stack:
            node, done = stack.pop()
            if done:
                order.append(node)
            elif node not in seen:
                seen.add(node)
                stack.append((node, True))
                stack.extend((other, False) for other in sorted(graph.get(node, ())))
    seen.clear()
    cycles = []
    for start in reversed(order):
        if start in seen:
            continue
        group, stack = [], [start]
        while stack:
            node = stack.pop()
            if node not in seen:
                seen.add(node)
                group.append(node)
                stack.extend(inverse[node])
        if len(group) > 1:
            cycles.append(sorted(group))
    return sorted(cycles)


def review(model):
    types = {n["id"]: n for n in model["nodes"] if n["kind"] != "external"}
    graph, modules, incoming = defaultdict(set), defaultdict(set), defaultdict(set)
    directions, coupling = [], defaultdict(list)
    for index, edge in enumerate(model["edges"]):
        a, b = edge["from"], edge["to"]
        if b not in types:
            continue
        graph[a].add(b)
        incoming[b].add(a)
        source, target = types[a], types[b]
        pair = source["module"], target["module"]
        if pair[0] != pair[1]:
            modules[pair[0]].add(pair[1])
            coupling[pair].append(index)
        if (source["layer"], target["layer"]) in {
            ("resource","repository"), ("repository","service"), ("repository","resource"),
            ("service","resource"), ("entity","resource"), ("entity","service")
        }:
            directions.append(index)
    metrics = {}
    candidates = []
    for key, node in types.items():
        layers = sorted({types[t]["layer"] for t in graph[key]} - {"other"})
        metrics[key] = dict(fanIn=len(incoming[key]), fanOut=len(graph[key]),
                            methods=len(node["methods"]), targetLayers=layers)
        if len(graph[key]) >= 8 or len(layers) >= 4:
            candidates.append(key)
    return dict(metrics=metrics, classCycles=components(graph), moduleCycles=components(modules),
                moduleDependencies=[dict(source=a, target=b, edgeIndexes=ids)
                                    for (a,b),ids in sorted(coupling.items())],
                heuristics=dict(directionEdgeIndexes=directions, concentrationCandidates=candidates,
                                responsibilityCandidates=[k for k in candidates
                                    if len(metrics[k]["targetLayers"]) >= 4]),
                coverage="partial" if model["warnings"] else "syntactic")


def shape(node):
    return {key: [{k:v for k,v in member.items() if k != "line"} for member in node[key]]
            if key in ("fields","methods") else node[key]
            for key in ("declarationHash","kind","annotations","fields","methods","extends","implements","typeParameters")}


def persistence(nodes):
    result = {}
    for key, node in nodes.items():
        bases = node["implements"] + node["extends"]
        annotations = [a for a in node["annotations"] if re.match(r"@(?:[\w.]+\.)?(Entity|Table|Embeddable)\b", a)]
        if node["layer"] in ("repository", "entity") or annotations or any("Repository" in x for x in bases):
            result[key] = dict(bases=bases, annotations=annotations, layer=node["layer"],
                               path=node["path"], line=node["line"])
    return result


def compare(before, after, matches):
    focused = set(before["focus"]) | set(after["focus"])
    left, right = [{n["id"]:n for n in m["nodes"] if n["id"] in focused} for m in (before,after)]
    removed, added = sorted(left.keys()-right.keys()), sorted(right.keys()-left.keys())
    matches = [tuple(pair) for pair in matches]
    confirmed = dict(matches)
    if len(confirmed)!=len(matches) or len(set(confirmed.values()))!=len(matches):
        raise ValueError("Confirmed matches must be one-to-one")
    for a,b in matches:
        if a not in removed or b not in added:
            raise ValueError("Expected removed and added IDs for --match: "+a+" / "+b)
    suggested = []
    by_name, by_members = defaultdict(list), defaultdict(list)
    def members(n):
        return tuple(sorted(m["name"] for m in n["fields"]+n["methods"] if m["name"]!=n["name"]))
    for b in added:
        if b not in confirmed.values():
            by_name[right[b]["name"]].append(b)
            by_members[members(right[b])].append(b)
    for a in removed:
        if a in confirmed:
            continue
        names = members(left[a])
        candidates = set(by_name[left[a]["name"]])
        if names:
            candidates.update(by_members[names])
        for b in sorted(candidates):
            if left[a]["kind"]==right[b]["kind"] and left[a]["language"]==right[b]["language"]:
                suggested.append(dict(old=a,new=b,sameName=left[a]["name"]==right[b]["name"],
                                      sameMembers=bool(names and names==members(right[b]))))
    modified, shifts = [], []
    for a,b in sorted([(k,k) for k in left.keys() & right.keys()] + matches):
        old,new = left[a],right[b]
        x,y = shape(old),shape(new)
        differences = [k for k in x if x[k]!=y[k]]
        if differences or old["path"]!=new["path"] or a!=b:
            modified.append(dict(old=a,new=b,changed=differences,relocated=old["path"]!=new["path"]))
        if old["layer"]!=new["layer"] or old["module"]!=new["module"] or "methods" in differences:
            shifts.append(dict(old=a,new=b,fromRole=[old["module"],old["layer"]],
                               toRole=[new["module"],new["layer"]],signatureChange="methods" in differences))
    def edges(m):
        return {(e["from"], e["to"], e["kind"]):e for e in m["edges"] if e["from"] in focused or e["to"] in focused}
    first, second = edges(before), edges(after)
    result = dict(added=added, removed=removed, modified=modified, confirmed=confirmed,
                  possibleRenames=suggested, responsibilitySignals=shifts,
                  edgesAdded=[second[k] for k in sorted(second.keys()-first.keys())],
                  edgesRemoved=[first[k] for k in sorted(first.keys()-second.keys())],
                  persistenceBefore=persistence(left), persistenceAfter=persistence(right),
                  modules=[dict(sorted(Counter(n["module"] for n in side.values()).items())) for side in (left,right)])
    # Keep raw ID changes for audit and reconcile only explicit identity mappings.
    normalized = {(confirmed.get(a,a), confirmed.get(b,b),kind):edge
                  for (a,b,kind),edge in first.items()}
    result["reconciled"] = dict(
        added=sorted(set(added)-set(confirmed.values())),
        removed=sorted(set(removed)-set(confirmed)),
        edgesAdded=[second[k] for k in sorted(second.keys()-normalized.keys())],
        edgesRemoved=[normalized[k] for k in sorted(normalized.keys()-second.keys())])
    result["moduleChanges"] = {}
    for name, model in (("before",before),("after",after)):
        labels = {n["id"]:n["module"] for n in model["nodes"]}
        pairs = Counter((labels[e["from"]],labels[e["to"]]) for e in edges(model).values()
                        if labels[e["from"]]!=labels[e["to"]] and labels[e["to"]]!="external")
        result["moduleChanges"][name] = [dict(source=a,target=b,count=c) for (a,b),c in sorted(pairs.items())]
    result["persistenceChanges"] = dict(
        added=sorted(result["persistenceAfter"].keys()-result["persistenceBefore"].keys()),
        removed=sorted(result["persistenceBefore"].keys()-result["persistenceAfter"].keys()),
        changed=sorted(k for k in result["persistenceBefore"].keys() & result["persistenceAfter"].keys()
                       if any(result["persistenceBefore"][k][f]!=result["persistenceAfter"][k][f]
                              for f in ("annotations","bases","layer"))))
    if "review" in before:
        result["indicators"] = {}
        for label, model in (("before",before),("after",after)):
            audit = model["review"]
            result["indicators"][label] = {
                "classCycleComponents":len(audit["classCycles"]),
                "moduleCycleComponents":len(audit["moduleCycles"]),
                "interModuleEdges":sum(len(item["edgeIndexes"]) for item in audit["moduleDependencies"]),
                "heuristicDirectionFlags":len(audit["heuristics"]["directionEdgeIndexes"]),
                "heuristicConcentrationFlags":len(audit["heuristics"]["concentrationCandidates"])
            }
        result["metricDeltas"] = {a:{k:after["review"]["metrics"][b][k]-before["review"]["metrics"][a][k]
            for k in ("fanIn","fanOut","methods")} for a,b in sorted([(k,k) for k in left.keys() & right.keys()] + matches)}
    return result
