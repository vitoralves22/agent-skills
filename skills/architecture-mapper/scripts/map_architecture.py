#!/usr/bin/env python3
"""Read-only source inventory, AST-backed class extraction and local rendering."""
import sys
sys.dont_write_bytecode = True
import argparse
from collections import Counter, defaultdict
import hashlib
import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
SKIP = {".git", ".idea", ".vscode", ".angular", ".next", "node_modules", "target",
        "build", "dist", "coverage", "vendor", ".venv", "__pycache__", "generated", "generated-sources"}
MANIFESTS = {"pom.xml", "build.gradle", "build.gradle.kts", "settings.gradle", "package.json",
             "angular.json", "docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml",
             "Dockerfile", "Chart.yaml", "values.yaml"}
TEST_NAMES = {"test", "tests", "__tests__", "it", "integration-test", "e2e"}
TYPE = re.compile(r"[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*")
SYMBOL = {"public": "+", "protected": "#", "private": "-", "package": "~"}

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def dump(path, contents):
    path.write_text(json.dumps(contents, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def category(path):
    if path.endswith(".java"): return "backend"
    if path.endswith((".ts", ".tsx")) and not path.endswith(".d.ts"): return "frontend"
    if path.endswith(".sql"): return "database"
    if Path(path).name in MANIFESTS or Path(path).name.startswith("Dockerfile."): return "manifest"
    if path.endswith((".yaml", ".yml", ".properties")): return "config"
    return None

def inventory(root, include_tests):
    result = defaultdict(list)
    for current, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not d.startswith(".") and not (Path(current)/d).is_symlink())
        for name in sorted(files):
            p = Path(current)/name
            if p.is_symlink() or not p.is_file() or name.startswith("."): continue
            rel = p.relative_to(root).as_posix()
            parts = set(Path(rel).parts)
            if any(x in rel for x in ("\n", "\r")): continue
            if not include_tests and (parts & TEST_NAMES or re.search(r"(?:Test|Tests|IT)\.java$|\.(?:spec|test)\.tsx?$", name)): continue
            c = category(rel)
            if c: result[c].append(rel)
    return dict(sorted(result.items()))

def module_match(filename, module):
    if module == "all": return True
    path = filename.casefold()
    return module.casefold() in re.split(r"[/._-]", path) or path.startswith(module.casefold().rstrip("/")+"/")

def execute(cmd, **kwargs):
    return subprocess.run(cmd, text=True, encoding="utf-8", errors="replace",
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kwargs)

def extract(root, paths, lang, compiler=None):
    if not paths: return [], []
    missing = "Java JDK" if lang == "java" else "Node.js"
    binary = "java" if lang == "java" else "node"
    if not shutil.which(binary): return [], [f"{missing} unavailable; {len(paths)} source files not parsed."]
    with tempfile.TemporaryDirectory(prefix="architecture-mapper-") as temp:
        f = Path(temp)/"input"
        absolute = [str(root/p) for p in paths]
        if lang == "java":
            f.write_text("\n".join(absolute)+"\n", encoding="utf-8")
            command = ["java", str(HERE/"JavaExtract.java"), str(f)]
        else:
            dump(f, {"root":str(root),"files":absolute,"compiler":compiler})
            command = ["node", str(HERE/"typescript-extract.cjs"), str(f)]
        try:
            result = execute(command, cwd=root, timeout=180)
        except (OSError, subprocess.TimeoutExpired) as e:
            return [], [f"{lang} extraction did not complete: {e}"]
    warnings = [l.replace(str(root)+os.sep,"") for l in result.stderr.splitlines() if l.strip()]
    if result.returncode:
        warnings.append(f"{lang} extractor failed (exit {result.returncode}); do not treat missing declarations as absent.")
        return [], warnings
    nodes=[]
    for line in result.stdout.splitlines():
        n=json.loads(line)
        n["path"]=Path(n["path"]).resolve().relative_to(root).as_posix()
        nodes.append(n)
    return nodes,warnings

def resolve_edges(nodes, detail, warnings=None):
    warnings = warnings if warnings is not None else []
    external = {}
    def outside(name, language):
        key = "external:" + language + ":" + name
        if key in external: return key
        external[key] = dict(id=key, name=name.split(".")[-1], qualified=name,
            package="external", language=language, kind="external", fields=[], methods=[],
            module="external", layer="external", references=[])
        return key

    by_id={n["id"]:n for n in nodes}
    java={n["qualified"]:n["id"] for n in nodes if n["language"]=="java"}
    ts=defaultdict(list)
    for n in nodes:
        if n["language"]=="typescript": ts[n["path"]].append(n)
    def resolve(n, token, heritage):
        if n["language"]=="java":
            if token in java: return java[token]
            # Explicit imports override same-package simple names; no global-name guesses.
            head,*suffix=token.split(".")
            imported=[i+("."+".".join(suffix) if suffix else "") for i in n["imports"] if i.rsplit(".",1)[-1]==head]
            if imported:
                hits={java[i] for i in imported if i in java}
                if len(hits)==1: return next(iter(hits))
                if heritage and len(imported)==1: return outside(imported[0],"java")
                return None
            candidates=[n["package"]+"."+token if n["package"] else token]
            parts=n["qualified"].split(".")
            for k in range(len(parts),len(n["package"].split(".")),-1):
                candidates.append(".".join(parts[:k])+"."+token)
            hits={java[q] for q in candidates if q in java}
            if not hits:
                hits={java[i[:-1]+token] for i in n["imports"]
                      if i.endswith(".*") and i[:-1]+token in java}
            if len(hits)>1:
                warnings.append(f"Ambiguous type {token} in {n['path']}")
            if not hits and heritage and "." in token and token[0].islower():
                return outside(token,"java")
            return next(iter(hits)) if len(hits)==1 else None
        head, _, tail = token.partition(".")
        lexical = n["name"].rpartition(".")[0]
        hits={x["id"] for x in ts[n["path"]] if x["name"] in (token,lexical+"."+token)}
        for im in n["imports"]:
            if im["local"]!=head: continue
            if not im["from"].startswith("."):
                if heritage: return outside(im["from"]+"."+ (tail or im["imported"]), "typescript")
                continue
            symbol = tail if im["imported"]=="*" else im["imported"]+("."+tail if tail else "")
            stem=os.path.normpath(os.path.join(os.path.dirname(n["path"]),im["from"])).replace(os.sep,"/")
            if stem.endswith(".js"): stem=stem[:-3]
            options=[stem, stem+".ts",stem+".tsx",stem+"/index.ts",stem+"/index.tsx"]
            for option in options:
                for x in ts[option]:
                    if (symbol!="default" and x["name"]==symbol) or (symbol=="default" and x.get("default")): hits.add(x["id"])
        return next(iter(hits)) if len(hits)==1 else None
    edges=defaultdict(list)
    def add(n, raw, kind, label, line, heritage=False, local_type_params=()):
        if heritage and "<" in raw:
            add(n, raw.partition("<")[2].rsplit(">",1)[0], "generic", raw, line)
        if heritage: raw=raw.split("<",1)[0].strip()
        for token in TYPE.findall(re.sub(r"""['"][^'"]*['"]|@[\w.]+|\b\w+\s*\??:(?!:)""", " ", raw)):
            if token.split(".",1)[0] in set(n.get("typeParameters",[])) | set(local_type_params): continue
            target=resolve(n,token,heritage)
            if target and target!=n["id"] and (target in by_id or target in external):
                key=(n["id"],target,kind)
                evidence={"path":n["path"],"line":line,"member":label,"type":raw}
                if target in external: external[target]["references"].append(evidence)
                if evidence not in edges[key]: edges[key].append(evidence)
    for n in nodes:
        for key,kind in (("extends","extends"),("implements","implements")):
            for t in n[key]: add(n,t,kind,key,n["line"],True)
        for f in n["fields"]: add(n,f["type"],"field",f["name"],f["line"])
        if detail!="overview":
            for m in n["methods"]:
                if detail=="standard" and m["visibility"]=="private": continue
                for t in [m["return"],*(p["type"] for p in m["params"])]:
                    add(n,t,"signature",m["name"],m["line"],local_type_params=m.get("typeParameters",[]))
    nodes.extend(external[k] for k in sorted(external))
    return [{"from":a,"to":b,"kind":k,"category":"code" if k in ("extends","implements") else "type","evidence":v} for (a,b,k),v in sorted(edges.items())]

def fields_methods(n, detail):
    if detail=="overview": return [],[]
    f=n["fields"]
    m=[x for x in n["methods"] if detail=="complete" or x["visibility"]!="private"]
    return f,m

def field_text(f):
    return f'{SYMBOL.get(f["visibility"],"~")}{f["name"]} : {f["type"]}'.rstrip(" :")

def method_text(m):
    args=", ".join(p["name"]+(": "+p["type"] if p["type"] else "") for p in m["params"])
    return f'{SYMBOL.get(m["visibility"],"~")}{m["name"]}({args})'+(": "+m["return"] if m["return"] else "")

def quoted(s): return json.dumps(str(s),ensure_ascii=False)
def safe(s):
    # Keep declaration text single-line; never allow source text to create new directives.
    return re.sub(r'[{}\[\]"\x00-\x1f]'," ",s).strip()

def render_sources(nodes, edges, detail):
    aliases={n["id"]:f"C{i+1}" for i,n in enumerate(nodes)}
    counts=Counter(n["name"] for n in nodes)
    def display(n):
        return n["qualified"] if counts[n["name"]]>1 else n["name"]
    mer=["classDiagram","direction TB"]
    puml=["@startuml","hide empty members","skinparam classAttributeIconSize 0"]
    dot=["digraph Classes {","rankdir=TB;","graph [bgcolor=white];","node [shape=plain fontname=\"Arial\"];","edge [fontname=\"Arial\" fontsize=10];"]
    for n in nodes:
        a=aliases[n["id"]]; label=display(n); f,m=fields_methods(n,detail)
        members=[field_text(x) for x in f]+[method_text(x) for x in m]
        mer.append(f'  class {a}["{safe(label)}"] {{')
        if n["kind"]!="class": mer.append(f'    <<{safe(n["kind"])}>>')
        mer.extend("    "+safe(s).replace("<","~").replace(">","~") for s in members); mer.append("  }")
        kind=n["kind"] if n["kind"] in {"class","interface","enum"} else "class"
        stereotype="" if kind==n["kind"] else f' <<{n["kind"]}>>'
        puml.append(f'{kind} {quoted(safe(label))} as {a}{stereotype} {{')
        puml.extend("  "+safe(s) for s in members); puml.append("}")
        parts=[f'<TR><TD BGCOLOR="#DBEAFE"><B>{html.escape(label)}</B><BR/><FONT POINT-SIZE="10">{html.escape(n["kind"]+" · "+n["package"])}</FONT></TD></TR>']
        for group in ([field_text(x) for x in f],[method_text(x) for x in m]):
            if group: parts.append("<TR><TD ALIGN=\"LEFT\">"+"<BR ALIGN=\"LEFT\"/>".join(html.escape(s) for s in group)+"</TD></TR>")
        dot.append(f'{a} [label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="7" BGCOLOR="white">{"".join(parts)}</TABLE>>];')
    for e in edges:
        a,b=aliases[e["from"]],aliases[e["to"]]; k=e["kind"]
        op={"extends":"--|>","implements":"..|>","field":"-->","signature":"..>","generic":"..>"}[k]
        label={"extends":"","implements":"","field":"typed field","signature":"method signature","generic":"generic argument"}[k]
        line=f"{a} {op} {b}"+(f" : {label}" if label else "")
        mer.append("  "+line); puml.append(line)
        arrow="empty" if k in {"extends","implements"} else "vee"
        style="dashed" if k in {"implements","signature","generic"} else "solid"
        dot.append(f'{a} -> {b} [arrowhead={arrow} style={style} label={quoted(label)}];')
    puml.append("@enduml"); dot.append("}")
    return {"mermaid":"\n".join(mer)+"\n","plantuml":"\n".join(puml)+"\n","dot":"\n".join(dot)+"\n"}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    def common(p):
        p.add_argument("--root",type=Path,required=True)
        p.add_argument("--include-tests",action="store_true")
        p.add_argument("--module",default="all",help="Path segment or relative directory prefix")
    inv=sub.add_parser("inventory"); common(inv); inv.add_argument("--changed-since")
    cls=sub.add_parser("class"); common(cls)
    cls.add_argument("--scope",choices=["backend","frontend","all"],default="backend")
    cls.add_argument("--detail-level",choices=["overview","standard","complete"],default="standard")
    cls.add_argument("--format",choices=["mermaid","plantuml","dot","svg","html"],default="mermaid")
    cls.add_argument("--mode",choices=["preview","apply","compare"],default="preview")
    cls.add_argument("--out",type=Path,required=True)
    cls.add_argument("--reuse-model",type=Path,help="Prior model.json from same root, reused per unchanged source")
    cls.add_argument("--max-files",type=int,default=1000)
    from workflow import options, run
    options(cls)
    a=parser.parse_args(); root=a.root.resolve()
    if not root.is_dir(): parser.error("root must be an existing directory")
    if a.command=="inventory":
        data=inventory(root,a.include_tests)
        data={k:[p for p in v if module_match(p,a.module)] for k,v in data.items()}
        report={"root":str(root),"counts":{k:len(v) for k,v in data.items()},"files":data}
        if a.changed_since:
            ref=execute(["git","rev-parse","--verify","--end-of-options",a.changed_since+"^{commit}"],cwd=root)
            if ref.returncode: parser.error("invalid Git base commit/ref")
            diff=execute(["git","diff","--name-only","-z",ref.stdout.strip(),"--"],cwd=root)
            untracked=execute(["git","ls-files","--others","--exclude-standard","-z"],cwd=root)
            if diff.returncode or untracked.returncode: parser.error("Git inventory failed")
            report["changed_paths"]=sorted(set((diff.stdout+untracked.stdout).strip("\0").split("\0"))-{""})
        print(json.dumps(report,ensure_ascii=False,indent=2)); return
    try:
        run(a, root, sys.modules[__name__])
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.error(str(error))

if __name__=="__main__": main()
