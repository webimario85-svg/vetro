using System;
using System.IO;
using OmegaTube.Ui;
class ApprovedOpeningQa {
 static void Check(bool ok,string label){if(!ok)throw new Exception(label);}
 static int Main(string[] args){
  string res=args[0],source=args[1],data=Path.Combine(Path.GetTempPath(),"mtve-qa-"+Guid.NewGuid().ToString("N"));
  Directory.CreateDirectory(data);
  try{
   var o=new MusicProgramOpening(res,data);
   string[] keys={"madrugada","bom-dia","mix-brasil","disk","hits","top10","flashback","volume"};
   foreach(string k in keys)Check(o.Resolve("other",k,true)==null,"not approved "+k);
   foreach(string p in Directory.GetFiles(source,"mtve-opening-approved-*"))File.Copy(p,Path.Combine(data,Path.GetFileName(p)));
   foreach(string k in keys){
    Check(o.Resolve("other",k,true)=="video/mtve-review-"+k+".mp4","approved "+k);
    Check(o.Resolve(k,k,true)==null,"same block "+k);
    Check(o.Resolve("other",k,false)==null,"manual skip "+k);
   }
   Check(o.Resolve(null,"disk",true)==null,"startup");
   Check(o.Resolve("disk","interval",true)==null,"interval not block");
   Check(o.ResolveInterval(false,900000,900000)==null,"manual interval");
   Check(o.ResolveInterval(true,899999,900000)==null,"early interval");
   Check(o.ResolveInterval(true,900000,900000)=="video/mtve-review-interval.mp4","due interval");
   var marker=Path.Combine(data,"mtve-opening-approved-disk");
   File.WriteAllText(marker,new string('0',64));Check(o.Resolve("hits","disk",true)==null,"wrong hash");
   File.Copy(Path.Combine(source,Path.GetFileName(marker)),marker,true);
   var empty=new MusicProgramOpening(data,data);Check(empty.Resolve("hits","disk",true)==null,"missing video");
   Directory.CreateDirectory(Path.Combine(data,"video"));
   File.WriteAllText(Path.Combine(data,"video","mtve-review-disk.mp4"),"corrupt");
   Check(empty.Resolve("hits","disk",true)==null,"tampered asset");
   string bundled=Path.Combine(res,"mtve-grade.tsv");var director=new MusicDirectorShadow(bundled);
   string before=director.Step(539,0,"a",1,1000,50000,true,false,false,false,false,false,false,new[]{"credits"}).Split('|')[0];
   string still=director.Step(540,1,"a",1,2000,49000,true,false,false,false,false,false,false,new[]{"credits"}).Split('|')[0];
   Check(before=="bom-dia"&&still==before,"no midclip switch");
   string after=director.Step(540,2,"a",1,50000,0,false,false,false,true,false,false,false,new[]{"credits"}).Split('|')[0];
   Check(after=="mix-brasil"&&o.Resolve(before,after,true)=="video/mtve-review-mix-brasil.mp4","boundary opening");
   Check(o.Resolve(after,after,true)==null,"no repeat");
   Console.WriteLine("APPROVED_OPENING_QA_PASS: 43 checks");return 0;
  }finally{Directory.Delete(data,true);}
 }
}
