using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Globalization;
namespace OmegaTube.Ui {
internal sealed class MusicCuration {
    private readonly Dictionary<string,HashSet<string>> genres=new Dictionary<string,HashSet<string>>(StringComparer.Ordinal);
    private readonly Queue<string> artists=new Queue<string>(), tracks=new Queue<string>();
    private string lastId;
    internal int Tagged => genres.Count;
    internal MusicCuration(string path) {
        if(!File.Exists(path))return;
        var lines=File.ReadAllLines(path);
        if(lines.Length==0||lines[0]!="MTVE-GENRES-1")throw new FormatException("genre header");
        foreach(var line in lines.Skip(1)) {
            var f=line.Split('\t');
            if(f.Length!=2||f[0].Length!=11||genres.ContainsKey(f[0]))throw new FormatException("genre row");
            genres.Add(f[0],new HashSet<string>(f[1].Split(','),StringComparer.Ordinal));
        }
    }
    private static string Norm(string s) {
        var b=new StringBuilder();
        foreach(char c in (s??"").Normalize(NormalizationForm.FormD).ToLowerInvariant())
            if(char.IsLetterOrDigit(c))b.Append(c);
        return b.ToString();
    }
    private static string Track(MusicClip c)=>Norm(c.Artist)+"|"+Norm(c.Title);
    internal void Played(MusicClip c) {
        lastId=c.Id;artists.Enqueue(Norm(c.Artist));tracks.Enqueue(Track(c));
        while(artists.Count>3)artists.Dequeue();
        while(tracks.Count>20)tracks.Dequeue();
    }
    internal bool Fits(MusicClip c,string block) {
        if(block=="mix-brasil")return c.Region=="BR";
        if(block=="flashback")return c.Year>=1980&&c.Year<=2009;
        string[] desired=block=="volume"?new[]{"rock","metal","punk","alternative"}:
            block=="bom-dia"?new[]{"pop","acoustic","soft rock","mpb"}:
            block=="hits"?new[]{"pop","rock","dance"}:null;
        if(desired==null)return true;
        return genres.TryGetValue(c.Id,out var set)&&desired.Any(set.Contains);
    }
    internal string Select(MusicClip[] pool,int index,string block) {
        if(pool==null||index<0||index>=pool.Length)return "empty";
        int best=index,score=int.MaxValue;
        for(int i=index;i<pool.Length;i++){
            var c=pool[i];
            int s=(c.Id==lastId?32:0)+(tracks.Contains(Track(c))?8:0)+(Fits(c,block)?0:4)+(artists.Contains(Norm(c.Artist))?2:0);
            if(s<score){score=s;best=i;if(s==0)break;}
        }
        var selected=pool[best];pool[best]=pool[index];pool[index]=selected;
        return Fits(selected,block)?"fit":"fallback";
    }
}
}
