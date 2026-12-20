import com.sun.source.tree.*;
import com.sun.source.util.*;
import javax.tools.*;
import java.nio.file.*;
import java.util.*;
import java.security.MessageDigest;
import java.io.*;

class JavaExtract {
    static String json(Object x) {
        if (x == null) return "null";
        if (x instanceof Map<?,?> m) {
            var parts = new ArrayList<String>();
            m.forEach((k,v) -> parts.add(json(k)+":"+json(v)));
            return "{"+String.join(",",parts)+"}";
        }
        if (x instanceof Iterable<?> a) {
            var parts = new ArrayList<String>(); for (var v:a) parts.add(json(v));
            return "["+String.join(",",parts)+"]";
        }
        if (x instanceof Number || x instanceof Boolean) return x.toString();
        var b = new StringBuilder("\"");
        for(char c:x.toString().toCharArray()) {
            switch(c) {
                case '\\' -> b.append("\\\\");
                case '"' -> b.append("\\\"");
                case '\n' -> b.append("\\n");
                case '\r' -> b.append("\\r");
                case '\t' -> b.append("\\t");
                default -> {if(c<32) b.append(String.format("\\u%04x",(int)c)); else b.append(c);}
            }
        }
        return b.append('"').toString();
    }
    static Map<String,Object> obj(Object... pairs) {
        var m = new LinkedHashMap<String,Object>();
        for(int i=0;i<pairs.length;i+=2) m.put((String)pairs[i],pairs[i+1]);
        return m;
    }
    static List<String> strList(Iterable<?> xs) {
        var a=new ArrayList<String>(); for(var x:xs) a.add(x.toString()); return a;
    }
    static List<String> parameters(List<? extends TypeParameterTree> ps) {
        var names=new ArrayList<String>(); for(var p:ps) names.add(p.getName().toString()); return names;
    }
    static String vis(ModifiersTree m) {
        for (String v:List.of("public","protected","private"))
            if (strList(m.getFlags()).contains(v)) return v;
        return "package";
    }
    static String memberVis(ModifiersTree m, ClassTree owner) {
        String v=vis(m);
        return v.equals("package") && (owner.getKind()==Tree.Kind.INTERFACE || owner.getKind()==Tree.Kind.ANNOTATION_TYPE) ? "public":v;
    }
    static long line(CompilationUnitTree cu, Tree t, SourcePositions p) {
        long n=p.getStartPosition(cu,t);
        return n<0 ? 0 : cu.getLineMap().getLineNumber(n);
    }
    static String declarationHash(ClassTree tree) {
        try {
            var digest = MessageDigest.getInstance("SHA-256");
            return HexFormat.of().formatHex(digest.digest(tree.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8)));
        } catch (java.security.NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }
    static void visit(ClassTree t, String prefix, String pkg, String path,
                      List<String> imports, CompilationUnitTree cu, SourcePositions pos) {
        String name=t.getSimpleName().toString();
        if(name.isEmpty()) return;
        String id=prefix.isEmpty()?name:prefix+"."+name;
        var fields=new ArrayList<Object>(); var methods=new ArrayList<Object>();
        for(var member:t.getMembers()) {
            if(member instanceof VariableTree v && v.getType()!=null)
                fields.add(obj("name",v.getName().toString(),"type",v.getType().toString(),
                    "visibility",memberVis(v.getModifiers(),t),"line",line(cu,v,pos),"annotations",strList(v.getModifiers().getAnnotations())));
            if(member instanceof MethodTree m) {
                var ps=new ArrayList<Object>();
                for(var a:m.getParameters()) ps.add(obj("name",a.getName().toString(),"type",a.getType().toString()));
                methods.add(obj("name",m.getReturnType()==null?name:m.getName().toString(),
                    "return",m.getReturnType()==null?"":m.getReturnType().toString(),"params",ps,
                    "visibility",memberVis(m.getModifiers(),t),"line",line(cu,m,pos),"typeParameters",parameters(m.getTypeParameters())));
            }
        }
        var ext=new ArrayList<String>(); var impl=strList(t.getImplementsClause());
        if(t.getExtendsClause()!=null) ext.add(t.getExtendsClause().toString());
        if(t.getKind()==Tree.Kind.INTERFACE){ext.addAll(impl);impl=new ArrayList<>();}
        System.out.println(json(obj("id","java:"+id,"name",name,"qualified",id,"package",pkg,
            "declarationHash",declarationHash(t),"language","java","path",path,"line",line(cu,t,pos),"kind",t.getKind().name().toLowerCase(Locale.ROOT),
            "annotations",strList(t.getModifiers().getAnnotations()),"imports",imports,"fields",fields,
            "methods",methods,"extends",ext,"implements",impl,"typeParameters",parameters(t.getTypeParameters()))));
        for(var m:t.getMembers()) if(m instanceof ClassTree nested) visit(nested,id,pkg,path,imports,cu,pos);
    }
    public static void main(String[] args) throws Exception {
        var compiler=ToolProvider.getSystemJavaCompiler();
        if(compiler==null) throw new IllegalStateException("A full Java JDK is required");
        var diag=new DiagnosticCollector<JavaFileObject>();
        try(var fm=compiler.getStandardFileManager(diag,Locale.ROOT,java.nio.charset.StandardCharsets.UTF_8)) {
            List<String> input=Files.readAllLines(Path.of(args[0]));
            var task=(JavacTask)compiler.getTask(null,fm,diag,List.of("-proc:none"),null,
                fm.getJavaFileObjectsFromStrings(input));
            var units=new ArrayList<CompilationUnitTree>();
            task.parse().forEach(units::add);
            var invalid=new HashSet<String>();
            for(var d:diag.getDiagnostics()) if(d.getKind()==Diagnostic.Kind.ERROR) {
                if(d.getSource()==null) throw new IllegalArgumentException(d.getMessage(Locale.ROOT));
                invalid.add(d.getSource().toUri().toString());
                System.err.println("Parse error: "+d.getSource().getName()+":"+d.getLineNumber()+": "+d.getMessage(Locale.ROOT));
            }
            var pos=Trees.instance(task).getSourcePositions();
            for(var cu:units) {
                if(invalid.contains(cu.getSourceFile().toUri().toString())) continue;
                String pkg=cu.getPackageName()==null?"":cu.getPackageName().toString();
                var imports=new ArrayList<String>();
                for(var i:cu.getImports()) if(!i.isStatic()) imports.add(i.getQualifiedIdentifier().toString());
                String path=Path.of(cu.getSourceFile().toUri()).toString();
                for(var t:cu.getTypeDecls()) if(t instanceof ClassTree c) visit(c,pkg,pkg,path,imports,cu,pos);
            }
        }
    }
}
