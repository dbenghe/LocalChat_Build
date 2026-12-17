package localchat;

import java.io.IOException;
import java.nio.file.*;
import java.nio.file.attribute.BasicFileAttributes;
import java.util.*;

/** One user turn only. Share successful discovery between workers, never jobs or writes. */
final class TurnReads {
    interface Read { Tools.Result run() throws IOException; }
    private record Key(Object owner,String name,String args) {}
    private record Entry(String stamp,Tools.Result result,long time) {}
    private final Map<Key,Entry> entries=new HashMap<>();
    private int hits;
    synchronized int hits(){return hits;}

    interface LocalRead { Tools.Result run() throws IOException,Tools.ToolError; }
    synchronized Tools.Result local(Path file,String name,String args,LocalRead load) throws IOException,Tools.ToolError {
        Key key=new Key(file,name,args);
        int depth=name.equals("list_dir")?1:0;
        String before=stamp(file,depth);
        Entry prior=entries.get(key);
        if(before!=null && prior!=null && prior.stamp.equals(before)){hits++;return prior.result;}
        entries.remove(key);
        Tools.Result result=load.run();
        if(before!=null && !result.isError && entries.size()<64 && before.equals(stamp(file,depth)))
            entries.put(key,new Entry(before,result,System.nanoTime()));
        return result;
    }

    Tools.Result skill(Path file,Read load) throws IOException {
        return cached(new Key(file,"skill",""),file,true,load);
    }

    Tools.Result pdf(Object server,String root,String name,Map<String,Object> args,Read load) throws IOException {
        if(root==null)return load.run();
        Path dir;
        try{dir=Path.of(root);}catch(InvalidPathException invalid){return load.run();}
        if(!dir.isAbsolute())return load.run();
        boolean inventory=name.equals("pdfcontrol_project_files");
        var params=new TreeMap<>(args);
        boolean document=name.equals("pdfcontrol_read_document");
        if(inventory||document){
            if(!(args.get("project") instanceof String id)||!id.matches("[0-9]{6}"))return load.run();
            dir=dir.resolve(id);
            if(document){
                if(!(args.get("path") instanceof String relative)||relative.isBlank())return load.run();
                try{
                    dir=dir.getParent().toRealPath().resolve(id);
                    Path rel=Path.of(relative);
                    if(rel.getRoot()!=null||!rel.equals(rel.normalize()))return load.run();
                    Path file=dir.resolve(rel);
                    if(!file.startsWith(dir)||!Files.isRegularFile(file)||!file.toRealPath().equals(file))return load.run();
                    dir=file;
                }catch(IOException|InvalidPathException unavailable){return load.run();}
            }
            if(inventory&&Boolean.FALSE.equals(params.get("include_generated")))params.remove("include_generated");
            if(Integer.valueOf(0).equals(params.get("offset"))||Long.valueOf(0).equals(params.get("offset")))params.remove("offset");
        }else if(!name.equals("pdfcontrol_status")||!args.isEmpty())return load.run();
        return cached(new Key(server,name,Json.write(params)),dir,inventory,load);
    }

    private synchronized Tools.Result cached(Key key,Path source,boolean recursive,Read load) throws IOException {
        String stamp=stamp(source,recursive);
        if(stamp==null){entries.remove(key);return load.run();}
        Entry prior=entries.get(key);
        if(prior!=null && prior.stamp.equals(stamp) &&
                (!key.name.equals("pdfcontrol_status") || System.nanoTime()-prior.time<60_000_000_000L)){
            hits++;
            return prior.result;
        }
        entries.remove(key);
        Tools.Result result=load.run();
        if(result.isError||entries.size()>=64)return result;
        if(!key.name.equals("skill")){
            try{
                Object data=Json.parse(result.text);
                if(Json.get(data,"error")!=null)return result;
                if(key.name.equals("pdfcontrol_status")?!Boolean.TRUE.equals(Json.get(data,"ready")):
                    key.name.equals("pdfcontrol_read_document")?
                    !Boolean.TRUE.equals(Json.get(data,"source_unchanged"))||!"markdown".equals(Json.str(data,"format"))||!(Json.get(data,"text") instanceof String):
                    !(Json.get(data,"files") instanceof List<?>))return result;
            }catch(RuntimeException invalid){return result;}
        }
        if(stamp.equals(stamp(source,recursive)))entries.put(key,new Entry(stamp,result,System.nanoTime()));
        return result;
    }

    // Inventory contains paths and sizes. Decline reuse when the tree cannot be certified.
    private static String stamp(Path source,boolean recursive){
        return stamp(source,recursive?Integer.MAX_VALUE:0);
    }
    private static String stamp(Path source,int depth){
        try(var stream=Files.walk(source,depth)){
            var items=new TreeMap<String,String>();
            var it=stream.iterator();
            while(it.hasNext()){
                Path p=it.next();
                var a=Files.readAttributes(p,BasicFileAttributes.class,LinkOption.NOFOLLOW_LINKS);
                if(a.isSymbolicLink()||a.isOther()||items.size()>=5000)return null;
                items.put(p.toString(),a.fileKey()+"|"+a.size()+"|"+a.lastModifiedTime());
            }
            return ModelCatalog.hash(Json.write(items));
        }catch(IOException|RuntimeException unavailable){return null;}
    }
}
