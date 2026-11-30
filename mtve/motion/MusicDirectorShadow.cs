using System;
using System.Collections.Generic;
using System.IO;
using System.Globalization;

namespace OmegaTube.Ui {
internal sealed class MusicDirectorShadow {
    private readonly string[] grade;
    private string block, clip, last, overlay;
    private int instance=-1;
    private long lastNow=-1, until;
    private readonly HashSet<string> shown=new HashSet<string>();
    private readonly Dictionary<string,long> lastShown=new Dictionary<string,long>();
    private static readonly string[] Order={"countdown","credits","up-next","weather"};
    private static readonly int[] Duration={5000,10000,8000,8000};
    private static readonly HashSet<string> Keys=new HashSet<string>{"madrugada","bom-dia","mix-brasil","disk","hits","top10","flashback","volume"};
    internal MusicDirectorShadow(string path) { grade=LoadGrade(File.ReadAllLines(path)); }
    internal static string[] LoadGrade(string[] lines) {
        if(lines.Length<2 || lines.Length>1441 || lines[0]!="MTVE-GRADE-1") throw new FormatException("grade header");
        var result=new string[1440]; int cursor=0;
        for(int i=1;i<lines.Length;i++) {
            var f=lines[i].Split('\t'); int start,end;
            if(f.Length!=3 || !int.TryParse(f[0],NumberStyles.None,CultureInfo.InvariantCulture,out start) ||
               !int.TryParse(f[1],NumberStyles.None,CultureInfo.InvariantCulture,out end) ||
               start!=cursor || end<=start || end>1440 || !Keys.Contains(f[2])) throw new FormatException("grade row");
            while(cursor<end) result[cursor++]=f[2];
        }
        if(cursor!=1440) throw new FormatException("grade incomplete");
        return result;
    }
    private bool Due(string kind,long now,long gap) {
        return !lastShown.ContainsKey(kind) || now-lastShown[kind]>=gap;
    }
    internal string Step(int minute,long now,string id,int playInstance,long position,long remaining,bool playing,
                         bool transition,bool bumper,bool boundary,bool upcoming,bool weather,bool ranking,
                         IEnumerable<string> approved) {
        if(now<lastNow) throw new ArgumentException("monotonic clock required");
        lastNow=now;
        string target=grade[minute];
        if(block==null) block=target;
        string pending=target==block?null:target;
        string insertion=null;
        var allowed=new HashSet<string>(approved);
        if(boundary && !bumper && !transition && pending!=null) {
            block=pending;pending=null;
            if(allowed.Contains("program:"+block)) insertion="program:"+block;
        }
        if(clip!=id || instance!=playInstance) {
            clip=id;instance=playInstance;shown.Clear();overlay=null;
        }
        if(!upcoming) allowed.Remove("up-next");
        if(!weather) allowed.Remove("weather");
        if(!ranking || block!="top10") allowed.Remove("countdown");
        if(overlay!=null && !allowed.Contains(overlay)) overlay=null;
        if(transition || bumper || boundary || insertion!=null || !playing || string.IsNullOrEmpty(id) || remaining<=200) overlay=null;
        else {
            if(overlay!=null && (now>=until || remaining<until-now+200)) overlay=null;
            if(overlay==null) {
                bool[] ready={true,position>=1000 && position<10000,position>=25000 && Due("up-next",now,300000),position>=30000 && Due("weather",now,900000)};
                for(int i=0;i<Order.Length;i++) {
                    string kind=Order[i];
                    if(ready[i] && allowed.Contains(kind) && !shown.Contains(kind) && remaining>=Duration[i]+1000) {
                        overlay=kind;until=now+Duration[i];shown.Add(kind);lastShown[kind]=now;break;
                    }
                }
            }
        }
        string action=!playing||transition||bumper||boundary||insertion!=null?"hold":"continue";
        return block+"|"+(pending??"none")+"|"+(insertion??"none")+"|"+(overlay??"none")+"|"+action;
    }
    private readonly System.Diagnostics.Stopwatch clock=System.Diagnostics.Stopwatch.StartNew();
    internal void Observe(string id,int playInstance,long position,long remaining,bool playing,bool covered,bool boundary,Action<string> log) {
        DateTime local=DateTime.UtcNow.AddHours(-3); // Maceio operational timezone (UTC-03).
        // New art/ranking/weather remain unapproved. No queue or UI mutation.
        string state=Step(local.Hour*60+local.Minute,clock.ElapsedMilliseconds,id,playInstance,position,remaining,playing,covered,false,boundary,false,false,false,new[]{"credits"});
        if(state!=last) {log("MTVE director shadow "+state);last=state;}
    }
}
}
