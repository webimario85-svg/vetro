using System;
using System.IO;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using System.Security.Cryptography;
using System.Text;

namespace OmegaTube.Ui {
internal static class MusicEditorialPool {
    private const int MinTotal=40, MinRegion=10, MaxBytes=2*1024*1024;
    // Only the separately exported, signed-package resource is accepted.
    // No legacy list and no hardcoded fallback.
    public static MusicClip[] Load(string path,string expectedHash) {
        if (string.IsNullOrEmpty(expectedHash)||!Regex.IsMatch(expectedHash,@"\A[A-Fa-f0-9]{64}\z")) throw new InvalidDataException("Editorial hash missing");
        var info=new FileInfo(path);
        if(!info.Exists||info.Length<=0||info.Length>MaxBytes)throw new InvalidDataException("Editorial pool missing or oversized");
        byte[] raw=File.ReadAllBytes(path);
        if(raw.Length>MaxBytes)throw new InvalidDataException("Editorial pool oversized");
        using(var sha=SHA256.Create()) {
            if(!string.Equals(BitConverter.ToString(sha.ComputeHash(raw)).Replace("-",""),expectedHash,StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Editorial pool hash mismatch");
        }
        string content=new UTF8Encoding(false,true).GetString(raw);
        var rows=new List<MusicClip>();var seen=new HashSet<string>(StringComparer.Ordinal);
        int br=0,intl=0;
        string[] lines=content.Split('\n');
        for(int i=0;i<lines.Length;i++){
            string line=lines[i].TrimEnd('\r');
            if(line.Length==0&&i==lines.Length-1)continue;
            var f=line.Split('\t');
            int year;
            if(f.Length!=6||!Regex.IsMatch(f[0],@"\A[A-Za-z0-9_-]{11}\z")||!seen.Add(f[0])||
               string.IsNullOrWhiteSpace(f[1])||string.IsNullOrWhiteSpace(f[2])||
               f[1].Length>300||f[2].Length>300||f[4].Length>600||
               !int.TryParse(f[3],out year)||(year!=0&&(year<1900||year>2100))||
               (f[5]!="BR"&&f[5]!="INT"))throw new InvalidDataException("Invalid editorial row");
            foreach(var field in f)foreach(char c in field)if(char.IsControl(c))throw new InvalidDataException("Control character");
            if(f[5]=="BR")br++;else intl++;
            rows.Add(new MusicClip{Id=f[0],Artist=f[1],Title=f[2],Year=year,Director=f[4],Region=f[5]});
        }
        if(rows.Count<MinTotal||br<MinRegion||intl<MinRegion)throw new InvalidDataException("Insufficient editorial pool");
        return rows.ToArray();
    }
    public static MusicClip[] Interleave(MusicClip[] source,Random random) {
        var br=new List<MusicClip>();var intl=new List<MusicClip>();
        foreach(var c in source)(c.Region=="BR"?br:intl).Add(c);
        foreach(var list in new[]{br,intl})for(int i=list.Count-1;i>0;i--){
            int j=random.Next(i+1);var c=list[i];list[i]=list[j];list[j]=c;
        }
        var result=new List<MusicClip>();
        for(int i=0;i<Math.Max(br.Count,intl.Count);i++){
            if(i<br.Count)result.Add(br[i]);if(i<intl.Count)result.Add(intl[i]);
        }
        return result.ToArray();
    }
}
}
