using System;
using System.IO;
using System.Collections.Generic;
using System.Security.Cryptography;
namespace OmegaTube.Ui {
internal sealed class MusicProgramOpening {
    private static readonly Dictionary<string,string[]> Assets=new Dictionary<string,string[]> {
        {"flashback",new[]{"video/mtve-qa-flashback.mp4","42BDCA87647BAE7E194C1623A35B00190610E76E191076ADD10BE65908287C11"}},
        {"mix-brasil",new[]{"video/mtve-qa-mix-brasil.mp4","FF14D237F5123CD3064428B8C97813C9D258D54FEAE788AF8188A56498D4F941"}},
        {"volume",new[]{"video/mtve-qa-volume.mp4","4E77E253D3A19E58349944227461D82DC43E6DC51C40166C8EC52854793FE746"}}
    };
    private readonly string root,data;
    internal MusicProgramOpening(string root,string data){this.root=root;this.data=data;}
    internal string Resolve(string previous,string target,bool naturalEnd) {
        if(!naturalEnd||previous==null||previous==target||target==null||!Assets.TryGetValue(target,out var a))return null;
        // No silent preview auto-promoted: explicit hash approval required, and current assets are previews.
        string marker=Path.Combine(data,"mtve-opening-approved-"+target);
        if(!File.Exists(marker)||new FileInfo(marker).Length>128||File.ReadAllText(marker).Trim()!=a[1])return null;
        string path=Path.Combine(root,a[0]);
        if(!File.Exists(path))return null;
        using(var sha=SHA256.Create())using(var stream=File.OpenRead(path))
            if(BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","")!=a[1])return null;
        return a[0];
    }
}
}
