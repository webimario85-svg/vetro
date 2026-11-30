using System;
using System.Linq;
using OmegaTube.Ui;
namespace OmegaTube.Ui {
internal sealed class MusicClip { public string Id,Region;public int Year; }
}
class LiveQueueQa {
    static MusicClip C(string id,string region,int year)=>new MusicClip{Id=id,Region=region,Year=year};
    static void Assert(bool ok,string message){if(!ok)throw new Exception(message);}
    static int Main(){
        var q=new[]{C("played","BR",1999),C("int","INT",2020),C("br","BR",2022),C("old","INT",1991),C("br2","BR",2000)};
        var ids=q.Select(c=>c.Id).OrderBy(x=>x).ToArray();
        MusicLiveQueue.Prioritize(q,1,"mix-brasil","played");
        Assert(string.Join(",",q.Select(c=>c.Id))=="played,br,br2,int,old","regional order");
        MusicLiveQueue.Prioritize(q,2,"flashback","br");
        Assert(q[0].Id=="played"&&q[1].Id=="br"&&q[2].Id=="br2"&&q[3].Id=="old","boundary and era");
        Assert(q.Select(c=>c.Id).OrderBy(x=>x).SequenceEqual(ids),"no new/removed ids");
        MusicLiveQueue.Prioritize(q,0,"top10","played");
        Assert(q[0].Id!="played","avoid immediate repeat");
        var before=q.Select(c=>c.Id).ToArray();MusicLiveQueue.Prioritize(q,q.Length,"mix-brasil",null);
        Assert(q.Select(c=>c.Id).SequenceEqual(before),"exhausted queue");
        var only=new[]{C("one","INT",2025)};MusicLiveQueue.Prioritize(only,0,"mix-brasil","one");Assert(only[0].Id=="one","small pool");
        Console.WriteLine("LIVE QUEUE PASS: 6 checks");return 0;
    }
}
