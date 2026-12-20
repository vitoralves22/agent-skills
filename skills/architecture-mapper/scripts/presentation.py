"""Offline publication and bounded, editable group views."""
from collections import defaultdict
import json
import shutil


def write_graph(folder, nodes, edges, args, api):
    folder.mkdir(parents=True,exist_ok=True)
    sources = api.render_sources(nodes,edges,args.detail_level)
    fmt = args.format if args.format in ("mermaid","plantuml") else "dot"
    path = folder / ("classes."+{"mermaid":"mmd","plantuml":"puml","dot":"dot"}[fmt])
    path.write_text(sources[fmt],encoding="utf8")
    if args.format=="svg" or (args.format=="html" and shutil.which("dot") and len(nodes)<=60):
        if not shutil.which("dot"):
            raise ValueError("SVG requires local Graphviz. DOT and model saved.")
        result=api.execute(["dot","-Tsvg",str(path),"-o",str(folder/"classes.svg")],timeout=60)
        if result.returncode:
            raise ValueError(result.stderr)


def html_page(path,models,delta,api):
    template=(api.HERE.parent/"assets/viewer.html").read_text(encoding="utf8")
    payload=json.dumps(dict(models=models,delta=delta),ensure_ascii=False,separators=(",",":"))
    path.write_text(template.replace("MODEL_DATA",payload.replace("<","\\u003c")),encoding="utf8")


def publish(out,models,delta,args,api):
    if delta is not None:
        api.dump(out/"comparison.json",delta)
    for name,model in zip(["baseline","target"] if delta is not None else ["current"], models):
        folder=out/name if delta is not None else out
        folder.mkdir(exist_ok=True)
        selected=set(model["focus"])
        groups=defaultdict(list)
        labels={}
        for node in model["nodes"]:
            label=node[args.group_by] if args.group_by!="none" else node["module"]
            labels[node["id"]]=label
            if node["id"] in selected:
                groups[label].append(node["id"])
        macro=defaultdict(list)
        for i,e in enumerate(model["edges"]):
            a,b=labels[e["from"]],labels[e["to"]]
            if a!=b:
                macro[a,b].append(i)
        model["groups"]=dict(groups)
        model["macro"]=[dict(source=a,target=b,edgeIndexes=v) for (a,b),v in sorted(macro.items())]
        api.dump(folder/"model.json",model)
        if "review" in model:
            api.dump(folder/"review.json",model["review"])
        def view(ids, directory):
            edges=[e for e in model["edges"] if e["from"] in ids or e["to"] in ids]
            included=ids | {e[key] for e in edges for key in ("from","to")}
            nodes=[n if n["id"] in ids else dict(n,fields=[],methods=[]) for n in model["nodes"] if n["id"] in included]
            write_graph(directory,nodes,edges,args,api)
        view(selected,folder)
        if args.group_by!="none" or len(selected)>60:
            index=[]
            for label,ids in sorted(groups.items()):
                for start in range(0,len(ids),20):
                    part=ids[start:start+20]
                    directory=f"groups/{len(index)+1:03d}"
                    view(set(part),folder/directory)
                    index.append(dict(group=label,directory=directory,focus=part))
            api.dump(folder/"groups.json",index)
        if args.format=="html" or delta is not None or args.group_by!="none":
            html_page(folder/"classes.html",[model],None,api)
    if delta is not None:
        html_page(out/"index.html",models,delta,api)
