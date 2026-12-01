using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Security.Cryptography;
using OmegaTube.Ui;
namespace OmegaTube.Ui {internal sealed class MusicClip {public string Id,Artist,Title,Region,Director;public int Year;}}
class EditorialPoolQa {
 static void Check(bool b,string name){if(!b)throw new Exception(name);}
 static string Hash(string path){using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(path))).Replace("-","");}
 static string Row(int i,string region)=>i.ToString("D11")+"\tArtista\tClipe\t2000\t\t"+region;
 static void Reject(string path,string value,string label){File.WriteAllText(path,value,new UTF8Encoding(false));try{MusicEditorialPool.Load(path,Hash(path));throw new Exception(label+" accepted");}catch(InvalidDataException){}}
 static int Main(){
  var dir=Path.Combine(Path.GetTempPath(),"mtve-editorial-qa-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(dir);
  var path=Path.Combine(dir,"mtve-editorial-approved.tsv");
  try{
   string good=string.Join("\n",Enumerable.Range(1,40).Select(i=>Row(i,i<=20?"BR":"INT")))+"\n";
   File.WriteAllText(path,good,new UTF8Encoding(false));var hash=Hash(path);
   var rows=MusicEditorialPool.Load(path,hash);Check(rows.Length==40,"40 approved rows");
   var mixed=MusicEditorialPool.Interleave(rows,new Random(1));Check(mixed.Length==40&&mixed.Select(r=>r.Id).Distinct().Count()==40,"no loss or duplicates");
   Check(mixed.Take(20).Where((r,i)=>r.Region!=(i%2==0?"BR":"INT")).Count()==0,"interleaving");
   Reject(path,good+Row(1,"BR")+"\n","duplicate");
   Reject(path,good.Replace("00000000001","invalid!!!!"),"invalid id");
   Reject(path,good.Replace("\tBR","\tOTHER"),"invalid region");
   Reject(path,good.Replace("\t2000\t","\tbad\t"),"invalid year");
   Reject(path,good.Replace("\tClipe\t","\t\t"),"empty title");
   Reject(path,good.Replace("Artista","Art\0ista"),"control");
   Reject(path,string.Join("\n",Enumerable.Range(1,39).Select(i=>Row(i,i<=20?"BR":"INT"))),"under 40");
   Reject(path,string.Join("\n",Enumerable.Range(1,40).Select(i=>Row(i,i<=9?"BR":"INT"))),"under 10 BR");
   File.WriteAllText(path,good+"\n");try{MusicEditorialPool.Load(path,hash);throw new Exception("tamper accepted");}catch(InvalidDataException){}
   File.Delete(path);try{MusicEditorialPool.Load(path,hash);throw new Exception("missing accepted");}catch(InvalidDataException){}
   Console.WriteLine("EDITORIAL POOL PASS: 13 checks");return 0;
  }finally{Directory.Delete(dir,true);}
 }
}
