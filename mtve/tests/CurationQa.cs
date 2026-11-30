using System;
using System.IO;
using System.Linq;
using OmegaTube.Ui;
namespace OmegaTube.Ui {internal sealed class MusicClip {public string Id,Artist,Title,Region;public int Year;}}
class CurationQa {
 static MusicClip C(string id,string artist,string title,string region,int year)=>new MusicClip{Id=id,Artist=artist,Title=title,Region=region,Year=year};
 static void Check(bool yes,string label){if(!yes)throw new Exception(label);}
 static int Main(string[] args){
  var path=Path.Combine(args[0],"genres.tsv");File.WriteAllText(path,"MTVE-GENRES-1\n00000000001\trock\n00000000002\tmetal\n00000000003\tpop\n");
  var q=new MusicCuration(path);var a=C("00000000001","A","Song","INT",1995);var b=C("00000000002","B","Other","INT",2020);var c=C("00000000003","C","Third","BR",2000);var d=C("00000000004","A","Song","BR",1995);
  var pool=new[]{c,a,b,d};q.Played(a);
  Check(q.Select(pool,0,"volume")=="fit"&&pool[0]==b,"genre and artist gap");
  Check(q.Select(pool,1,"mix-brasil")=="fit"&&pool[1]==c,"region");
  Check(q.Select(pool,2,"flashback")=="fit","era");
  Check(pool.Distinct().Count()==4,"preserves ids");
  Check(!q.Fits(d,"volume")&&q.Tagged==3,"unknown not invented");
  var open=new MusicProgramOpening(args[0],args[0]);Check(open.Resolve("disk","flashback",true)==null,"no approval");
  Check(open.Resolve("disk","flashback",false)==null,"manual skip");
  Check(open.Resolve("flashback","flashback",true)==null,"no repetition");
  var marker=Path.Combine(args[0],"mtve-opening-approved-flashback");
  var video=Path.Combine(args[0],"video");Directory.CreateDirectory(video);
  string path2=Path.Combine(video,"mtve-qa-flashback.mp4");
  File.Copy(Path.Combine(args[1],"mtve-qa-flashback.mp4"),path2,true);
  try {
   File.WriteAllText(marker,"wrong");Check(open.Resolve("disk","flashback",true)==null,"wrong approval");
   File.WriteAllText(marker,"42BDCA87647BAE7E194C1623A35B00190610E76E191076ADD10BE65908287C11");
   Check(open.Resolve("disk","flashback",true)=="video/mtve-qa-flashback.mp4","approved exact asset");
   File.AppendAllText(path2,"tamper");Check(open.Resolve("disk","flashback",true)==null,"tampered asset");
  } finally {File.Delete(marker);File.Delete(path2);}
  Console.WriteLine("CURATION AND OPENING PASS: 11 checks");return 0;
 }
}
