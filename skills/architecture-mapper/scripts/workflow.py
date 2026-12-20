"""Read-only revision loading and model pipeline."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from collections import Counter, defaultdict

from analysis_model import classify, compare, review
from presentation import publish


def options(parser):
    parser.add_argument("--source-root", help="Relative source directory for both snapshots")
    parser.add_argument("--baseline")
    parser.add_argument("--target")
    parser.add_argument("--group-by", choices=["none","module","package","layer"], default="none")
    parser.add_argument("--architecture-review", choices=["true","false"], nargs="?", const="true", default="false")
    parser.add_argument("--module-root", help="Package or directory prefix above functional modules")
    parser.add_argument("--match", action="append", nargs=2, default=[], metavar=("OLD_ID","NEW_ID"))
    parser.add_argument("--reuse-dir", type=Path, help="Previous comparison output")


def git(root, *args):
    result = subprocess.run(["git","-C",str(root),*args], capture_output=True, check=False)
    if result.returncode:
        raise ValueError(result.stderr.decode(errors="replace").strip())
    return result.stdout


def eligible(path, args, api):
    if args.source_root and not Path(path).is_relative_to(args.source_root):
        return False
    parts = Path(path).parts
    if any(x in api.SKIP or x.startswith(".") for x in parts[:-1]):
        return False
    if not args.include_tests and (set(parts)&api.TEST_NAMES or
            api.re.search(r"(?:Test|Tests|IT)\.java$|\.(?:spec|test)\.tsx?$",path)):
        return False
    kind = api.category(path)
    return kind in ("backend","frontend") and args.scope in ("all",kind)


def snapshot(root, ref, destination, args, api):
    entries = []
    if ref=="WORKTREE":
        data = api.inventory(root,args.include_tests)
        for kind in ("backend","frontend"):
            entries.extend((p,None) for p in data.get(kind,[]) if eligible(p,args,api))
        revision = ref
    else:
        revision = git(root,"rev-parse","--verify","--end-of-options",ref+"^{commit}").decode().strip()
        for row in git(root,"ls-tree","-rz",revision,"--",".").split(b"\0"):
            if not row:
                continue
            meta,name = row.split(b"\t",1)
            mode,kind,oid = meta.split()
            path = name.decode()
            if mode not in (b"100644",b"100755") or not eligible(path,args,api):
                continue
            if any(c in path for c in "\r\n\\") or Path(path).is_absolute() or ".." in Path(path).parts:
                raise ValueError("Unsafe source path")
            entries.append((path,oid))
    if len(entries)>args.max_files:
        raise ValueError("Source limit exceeded before grouping. Raise --max-files explicitly.")
    destination.mkdir()
    if ref=="WORKTREE":
        for path,_ in entries:
            (destination/path).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(root/path,destination/path)
    else:
        with subprocess.Popen(["git","-C",str(root),"cat-file","--batch"],
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE) as reader:
            for path,oid in entries:
                reader.stdin.write(oid+b"\n")
                reader.stdin.flush()
                blob,kind,size = reader.stdout.readline().split()
                if blob!=oid or kind!=b"blob":
                    raise ValueError("Invalid source object")
                data = reader.stdout.read(int(size))
                if len(data)!=int(size) or reader.stdout.read(1)!=b"\n":
                    raise ValueError("Incomplete source object")
                (destination/path).parent.mkdir(parents=True,exist_ok=True)
                (destination/path).write_bytes(data)
            reader.stdin.close()
            if reader.wait():
                raise ValueError("Git object lookup failed")
    return revision


def extract(source,root,revision,args,api,previous):
    data = api.inventory(source,args.include_tests)
    paths = sorted(p for k in ("backend","frontend") for p in data.get(k,[]) if eligible(p,args,api))
    if len(paths)>args.max_files:
        raise ValueError("Too many sources. Raise --max-files explicitly.")
    hashes = {p:api.sha(source/p) for p in paths}
    compiler = None
    tools = {}
    if any(p.endswith(".java") for p in paths) and shutil.which("java"):
        tools["java"] = api.execute(["java","-version"]).stderr.splitlines()[0]
    if any(p.endswith((".ts",".tsx")) for p in paths) and shutil.which("node"):
        # Resolve from the trusted working installation, never from historical blobs.
        search = sorted({str(root/Path(p).parent) for p in paths if not p.endswith(".java")})
        lookup = api.execute(["node","-e","console.log(require.resolve('typescript',{paths:JSON.parse(require('fs').readFileSync(0,'utf8'))}))"],
                             cwd=root,input=json.dumps(search))
        if lookup.returncode==0:
            compiler = lookup.stdout.strip()
            tools["typescript"] = api.sha(Path(compiler))
    scripts = ["map_architecture.py","JavaExtract.java","typescript-extract.cjs","workflow.py"]
    key = hashlib.sha256(("".join(api.sha(api.HERE/n) for n in scripts)+json.dumps(tools)).encode()).hexdigest()
    cached, warnings = {}, []
    for old in previous:
        if old.get("extractor")!=key or old.get("root")!=str(root) or old.get("parseWarnings"):
            continue
        grouped = defaultdict(list)
        for n in old["nodes"]:
            if n["kind"]!="external":
                grouped[n["path"]].append(n)
        for p in hashes:
            if old["fingerprints"].get(p)==hashes[p]:
                cached[p]=grouped[p]
    nodes = [dict(n) for group in cached.values() for n in group]
    for kind,lang in (("backend","java"),("frontend","typescript")):
        files = [p for p in paths if p not in cached and api.category(p)==kind]
        new, issues = api.extract(source,files,lang,compiler)
        nodes.extend(new)
        warnings.extend(issues)
    duplicates = {k for k,v in Counter(n["id"] for n in nodes).items() if v>1}
    if duplicates:
        warnings.append("Duplicate declarations excluded: "+", ".join(sorted(duplicates)))
    nodes = sorted((n for n in nodes if n["id"] not in duplicates),key=lambda n:n["id"])
    if paths and not nodes and (warnings or args.mode!="compare"):
        raise ValueError("No declarations extracted. "+" ".join(warnings[:4]))
    return dict(root=str(root),revision=revision,extractor=key,tools=tools,fingerprints=hashes,
                nodes=nodes,warnings=list(warnings),parseWarnings=warnings,reused_files=len(cached),
                scope=args.scope,module=args.module,**{"detail-level":args.detail_level},
                sourceRoot=args.source_root,includeTests=args.include_tests,groupBy=args.group_by)


def run(args,root,api):
    out = args.out.resolve()
    comparing = args.mode=="compare"
    if comparing and not (args.baseline and args.target):
        raise ValueError("compare requires --baseline and --target")
    if not comparing and (args.baseline or args.target or args.match or args.reuse_dir):
        raise ValueError("Revision options require --mode compare")
    if (root in out.parents)!=(args.mode=="apply") or root==out:
        raise ValueError("Use a fresh directory outside the project for preview/compare and inside for apply")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError("Output must be new or empty")
    if args.source_root and (Path(args.source_root).is_absolute() or ".." in Path(args.source_root).parts):
        raise ValueError("--source-root must be relative to the project")
    if comparing and args.baseline=="WORKTREE":
        raise ValueError("Use a Git revision as baseline")
    previous = [api.read_json(args.reuse_model)] if args.reuse_model else []
    models = []
    with tempfile.TemporaryDirectory(prefix="architecture-sources-") as tmp:
        for name,ref in ([("baseline",args.baseline),("target",args.target)] if comparing else [("current",None)]):
            source = Path(tmp)/name if comparing else root
            rev = snapshot(root,ref,source,args,api) if comparing else "WORKTREE"
            if args.reuse_dir:
                previous.append(api.read_json(args.reuse_dir/name/"model.json"))
            model = extract(source,root,rev,args,api,previous)
            if comparing and model["parseWarnings"]:
                raise ValueError("Incomplete comparison: "+" ".join(model["parseWarnings"][:4]))
            models.append(model)
            previous.append(model)
    prefixes = {}
    for lang in ("java","typescript"):
        packages = [n["package"].replace("/",".").split(".") for m in models for n in m["nodes"] if n["language"]==lang]
        prefixes[lang] = args.module_root.replace("/",".").split(".") if args.module_root else (os.path.commonprefix(packages) if packages else [])
    for model in models:
        model["moduleRoots"]=prefixes
        model["version"]="2.0.0"
        model["snapshotHash"]=hashlib.sha256(json.dumps(model["fingerprints"],sort_keys=True).encode()).hexdigest()
        for n in model["nodes"]:
            classify(n,prefixes[n["language"]])
        model["edges"]=api.resolve_edges(model["nodes"],args.detail_level,model["warnings"])
        model["warnings"]=sorted(set(model["warnings"]))
        if args.architecture_review=="true":
            model["review"]=review(model)
        model["focus"]=[n["id"] for n in model["nodes"] if n["kind"]!="external" and api.module_match(n["path"],args.module)]
    if not any(m["focus"] for m in models):
        raise ValueError("No matching declarations")
    delta = compare(*models,args.match) if comparing else None
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent,prefix=".architecture-output-") as stage:
        staged = Path(stage)/"output"
        staged.mkdir()
        try:
            publish(staged,models,delta,args,api)
        except ValueError:
            if args.format=="svg" and not shutil.which("dot"):
                staged.rename(out)
            raise
        staged.rename(out)
    print(json.dumps(dict(output=str(out),files=sorted(p.name for p in out.iterdir()),
        revisions=[dict(revision=m["revision"],source_count=len(m["fingerprints"]),declarations=len(m["focus"]),
                        relationships=len(m["edges"]),reused_files=m["reused_files"],warnings=m["warnings"][:5])
                   for m in models]),indent=2))
