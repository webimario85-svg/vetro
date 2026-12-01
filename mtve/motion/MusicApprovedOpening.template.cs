using System;
using System.IO;
using System.Collections.Generic;
using System.Security.Cryptography;
namespace OmegaTube.Ui {
internal sealed class MusicProgramOpening {
    private static readonly Dictionary<string,string[]> Assets=new Dictionary<string,string[]> {};
    private readonly string root,data;
    internal MusicProgramOpening(string root,string data){this.root=root;this.data=data;}
    internal string Resolve(string previous,string target,bool naturalEnd) {
        if(!naturalEnd||string.IsNullOrEmpty(previous)||string.IsNullOrEmpty(target)||previous==target||target=="interval")return null;
        return Verified(target);
    }
    internal string ResolveInterval(bool naturalEnd,long playedMs,long intervalMs) {
        if(!naturalEnd||intervalMs<=0||playedMs<intervalMs)return null;
        return Verified("interval");
    }
    private string Verified(string key) {
        if(!Assets.TryGetValue(key,out var a))return null;
        // Explicit, exact hash approval. Never fall back to the silent draft.
        string marker=Path.Combine(data,"mtve-opening-approved-"+key);
        try {
            if(!File.Exists(marker)||new FileInfo(marker).Length>128||File.ReadAllText(marker).Trim()!=a[1])return null;
            string path=Path.Combine(root,a[0]);
            if(!File.Exists(path))return null;
            using(var sha=SHA256.Create())using(var stream=File.OpenRead(path))
                if(BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","")!=a[1])return null;
            return a[0];
        } catch(IOException){return null;} catch(UnauthorizedAccessException){return null;}
    }
}
}
