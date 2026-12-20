import json
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1]/"scripts"/"map_architecture.py"


class MapperTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name)
        self.repo = self.out/"repo"
        self.repo.mkdir()
        self.git("init","-q")
        self.git("config","user.email","fixture@example.invalid")
        self.git("config","user.name","Test")

    def git(self,*args):
        return subprocess.check_output(["git",*args],cwd=self.repo)

    def write(self,path,text):
        p = self.repo/path
        p.parent.mkdir(exist_ok=True,parents=True)
        p.write_text(text)

    def commit(self):
        self.git("add",".")
        self.git("-c","commit.gpgSign=false","commit","-qm","fixture")

    def map(self,folder,*args):
        dest = self.out/folder
        subprocess.run(["python3","-B",str(SCRIPT),"class","--root",str(self.repo),
                        "--out",str(dest),*args],check=True,stdout=subprocess.PIPE)
        return dest

    def test_compare(self):
        self.write("one/Api.java","package demo.one; public class Api { int value(){return 1;} }")
        self.write("one/Old.java","package demo.one; class Old { String code; }")
        self.commit()
        self.write("one/Api.java","package demo.one; import demo.two.*; public class Api { Repo repo; int value(){return 2;} }")
        (self.repo/"one/Old.java").rename(self.repo/"one/New.java")
        self.write("one/New.java","package demo.one; class New { String code; }")
        self.write("two/Repo.java","""package demo.two;
import demo.one.Api;
import io.quarkus.hibernate.orm.panache.PanacheRepositoryBase;
class Repo implements PanacheRepositoryBase<Row, Row.Key> { Api api; }
class Row { static class Key {} }""")
        self.commit()
        self.write("dirty.java","untracked")
        self.write("one/Api.java","local edits")
        def status():
            return (self.git("status","--porcelain"),self.git("worktree","list"),
                    self.git("diff"),self.git("rev-parse","HEAD"))
        initial = status()
        flags = ["--mode","compare","--baseline","HEAD~1","--target","HEAD",
                 "--group-by","module","--architecture-review","true","--format","html"]
        out = self.map("first",*flags)
        def read(path):
            return json.loads(path.read_text())
        delta = read(out/"comparison.json")
        self.assertIn("java:demo.one.Old",delta["removed"])
        self.assertIn("java:demo.one.New",delta["added"])
        self.assertEqual(delta["modified"][0]["new"],"java:demo.one.Api")
        self.assertTrue(delta["possibleRenames"])
        self.assertFalse(delta["confirmed"])
        model = read(out/"target/model.json")
        self.assertEqual(set(model["groups"]),{"one","two"})
        self.assertEqual(model["review"]["moduleCycles"],[["one","two"]])
        self.assertEqual(len(model["review"]["classCycles"]),1)
        self.assertEqual({e["to"] for e in model["edges"] if e["kind"]=="generic"},
                         {"java:demo.two.Row","java:demo.two.Row.Key"})
        self.assertTrue(any(e["kind"]=="implements" and e["to"].startswith("external:") for e in model["edges"]))
        self.assertTrue((out/"target/groups/001/classes.dot").is_file())
        html = (out/"index.html").read_text()
        payload = html.split('id="payload">')[1].split("</script>")[0]
        self.assertEqual(json.loads(payload)["delta"],delta)
        subprocess.run(["node","--check"],input=html.split("<script>")[-1].split("</script>")[0],text=True,check=True)
        again = self.map("again",*flags,"--reuse-dir",str(out))
        self.assertEqual(read(again/"comparison.json"),delta)
        self.assertEqual(read(again/"target/model.json")["reused_files"],3)
        limited = self.map("limited",*flags,"--reuse-dir",str(out),"--module","one",
                           "--match","java:demo.one.Old","java:demo.one.New")
        diff = read(limited/"comparison.json")
        self.assertTrue(diff["confirmed"])
        self.assertEqual(diff["reconciled"]["removed"],[])
        self.assertNotIn("java:demo.two.Row",diff["added"])
        self.assertTrue(diff["edgesAdded"])
        self.assertEqual(status(),initial)
        reverse=self.map("reverse","--mode","compare","--baseline","HEAD","--target","HEAD~1",
                         "--reuse-dir",str(out))
        self.assertEqual(read(reverse/"comparison.json")["edgesRemoved"],delta["edgesAdded"])
        self.assertEqual(status(),initial)

    def test_incremental(self):
        self.write("A.java","class A extends B { int f(){return 1;} }")
        self.write("B.java","class B {}")
        self.commit()
        self.write("A.java","class A extends B { int f(){return 2;} }")
        dest=self.map("body","--mode","compare","--baseline","HEAD","--target","WORKTREE")
        delta=json.loads((dest/"comparison.json").read_text())
        self.assertEqual(delta["modified"][0]["changed"],["declarationHash"])
        self.assertEqual(json.loads((dest/"target/model.json").read_text())["reused_files"],1)
        (self.repo/"B.java").unlink()
        refreshed=self.map("updated","--reuse-model",str(dest/"target/model.json"))
        model=json.loads((refreshed/"model.json").read_text())
        self.assertEqual(model["reused_files"],1)
        self.assertFalse(model["edges"])
        self.assertTrue((refreshed/"classes.mmd").is_file())

    def test_ambiguous_import_and_direction(self):
        self.write("feature/resource/ItemResource.java", """package demo.feature.resource;
import demo.first.*;
import demo.second.*;
import demo.feature.repository.ItemRepository;
class ItemResource { ItemRepository storage; Choice ambiguous; }
""")
        self.write("feature/repository/ItemRepository.java", "package demo.feature.repository; public class ItemRepository {}")
        for name in ("first","second"):
            self.write(name+"/Choice.java", "package demo."+name+"; public class Choice {}")
        out=self.map("audit","--architecture-review","true","--group-by","package")
        model=json.loads((out/"model.json").read_text())
        self.assertEqual(len(model["edges"]),1)
        self.assertEqual(model["review"]["heuristics"]["directionEdgeIndexes"],[0])
        self.assertTrue(model["warnings"])
        self.assertIn("demo.feature.resource",model["groups"])

    def test_typescript(self):
        if subprocess.call(["node","-e","require.resolve('typescript')"],cwd=self.repo,
                           stderr=subprocess.DEVNULL):
            self.skipTest("Set NODE_PATH to an installed TypeScript compiler")
        self.write("one/types.ts","export interface Item {} export class Base<T> {}")
        self.write("two/use.ts","""import * as Models from '../one/types.js';
import { Port } from 'external-library';
export class Client extends Models.Base<Models.Item> implements Port<Models.Item> {
  constructor(private item: Models.Item) {}
}
namespace Nested { export interface Result {} }
class Consumer { result: Nested.Result; }""")
        out=self.map("ts","--scope","frontend","--group-by","layer","--format","plantuml")
        model=json.loads((out/"model.json").read_text())
        self.assertEqual({e["kind"] for e in model["edges"]},{"field","extends","implements","generic","signature"})
        self.assertTrue(any(e["to"].endswith("#Nested.Result") for e in model["edges"]))
        self.assertTrue((out/"classes.puml").is_file())
