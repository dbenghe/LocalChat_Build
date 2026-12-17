package localchat;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;

public class TurnReadsTest {
    static void check(boolean ok){if(!ok)throw new AssertionError();}
    public static void main(String[] args)throws Exception{
        Path root=Files.createTempDirectory("turn-reads");
        Path dir=Files.createDirectory(root.resolve("983401"));
        Files.createDirectory(root.resolve("983402"));
        var probe=new TurnReads();
        Path f=Files.writeString(dir.resolve("first.txt"),"one");
        TurnReads.LocalRead read=()->Tools.Result.ok(Files.readString(f));
        var first=probe.local(f,"read_file","1/1",read);
        check(first==probe.local(f,"read_file","1/1",read));
        check(first!=probe.local(f,"read_file","2/1",read));
        var listing=probe.local(dir,"list_dir","name/1",read);
        Files.writeString(f,"longer");
        check(listing!=probe.local(dir,"list_dir","name/1",read));
        check(first!=probe.local(f,"read_file","1/1",read));
        Object serverForTest=new Object(); String tool="pdfcontrol_read_document";
        var docCalls=new AtomicInteger();
        TurnReads.Read doc=()->{docCalls.incrementAndGet();return Tools.Result.ok(Json.write(Json.obj("format","markdown","text",Files.readString(f),"source_unchanged",true)));};
        probe.pdf(serverForTest,root.toString(),tool,Map.of("project","983401","path","first.txt"),doc);
        probe.pdf(serverForTest,root.toString(),tool,Map.of("project","983401","path","first.txt","offset",0L),doc);
        check(docCalls.get()==1);
        probe.pdf(serverForTest,root.toString(),tool,Map.of("project","983401","path","first.txt","offset",1L),doc);
        Files.writeString(f,"changed again");
        probe.pdf(serverForTest,root.toString(),tool,Map.of("project","983401","path","first.txt"),doc);
        check(docCalls.get()==3);
        Files.delete(f);
        var cache=new TurnReads();
        var count=new AtomicInteger();
        Object server=new Object();
        TurnReads.Read load=()->{count.incrementAndGet();return Tools.Result.ok("{\"files\":[]}");};
        String files="pdfcontrol_project_files",status="pdfcontrol_status";
        Map<String,Object> args1=Map.of("project","983401");
        var pool=Executors.newFixedThreadPool(2);
        try{
            var start=new CyclicBarrier(2);
            Callable<Tools.Result> run=()->{start.await();return cache.pdf(server,root.toString(),files,args1,load);};
            var one=pool.submit(run);var two=pool.submit(run);
            check(one.get()==two.get()&&count.get()==1);
        }finally{pool.shutdownNow();}
        cache.pdf(server,root.toString(),files,Map.of("project","983401","offset",0L,"include_generated",false),load);
        check(count.get()==1);
        Files.writeString(dir.resolve("new.csv"),"first");
        cache.pdf(server,root.toString(),files,args1,load);
        Files.writeString(dir.resolve("new.csv"),"updated");
        cache.pdf(server,root.toString(),files,args1,load);
        cache.pdf(server,root.toString(),files,Map.of("project","983402"),load);
        cache.pdf(server,root.toString(),files,Map.of("project","983401","offset",100),load);
        cache.pdf(new Object(),root.toString(),files,args1,load);
        new TurnReads().pdf(server,root.toString(),files,args1,load);
        check(count.get()==7);
        for(int i=0;i<2;i++)cache.pdf(server,root.toString(),"pdfcontrol_job_status",args1,load);
        check(count.get()==9);
        for(int i=0;i<2;i++)cache.pdf(server,root.toString(),status,Map.of(),()->Tools.Result.error("failed"));
        for(int i=0;i<2;i++)cache.pdf(server,root.toString(),status,Map.of(),()->Tools.Result.ok("{\"ready\":false}"));
        for(int i=0;i<2;i++)cache.pdf(server,root.toString(),status,Map.of(),()->{count.incrementAndGet();return Tools.Result.ok("{\"ready\":true}");});
        check(count.get()==10);
        Path skill=Files.writeString(dir.resolve("SKILL.md"),"a");
        cache.skill(skill,load);cache.skill(skill,load);
        Files.writeString(skill,"changed");cache.skill(skill,load);
        check(count.get()==12);
        var guard=new ToolLoopGuard();
        var call=new ChatClient.ToolCall("a","read_skill",Map.of("name","productie-projecten"));
        guard.completed(call,Tools.Result.ok("Skill: productie-projecten\nSKILL_CONTENT:\nprivate body"));
        guard.completed(new ChatClient.ToolCall("w","write_file",Map.of("path","result.md")),Tools.Result.ok("ok"));
        guard.afterCompaction();
        var reminder=guard.before(new ChatClient.ToolCall("b","read_skill",Map.of("name"," Productie-Projecten ")));
        check(reminder!=null&&!reminder.text.contains("private body")&&guard.resumedSkills().contains("productie-projecten"));
        System.out.println("PASS TurnReadsTest");
    }
}
