using System;
using System.IO;
using OmegaTube.Ui;
class GradeReloadQa {
    static void Check(bool result,string label){if(!result)throw new Exception(label);}
    static int Main(string[] args){
        string bundled=Path.Combine(args[0],"grade.tsv"),live=Path.Combine(args[0],"override.tsv");
        File.WriteAllText(bundled,"MTVE-GRADE-1\n0\t540\tbom-dia\n540\t1440\tmix-brasil\n");
        File.Delete(live);
        var d=new MusicDirectorShadow(bundled,live);
        var approved=new[]{"credits"};
        Func<long,bool,string> step=(n,b)=>d.Step(545,n,"clip",1,1000,60000,true,false,false,b,false,false,false,approved);
        Check(step(0,false).StartsWith("mix-brasil|"),"bundled");
        File.WriteAllText(live,"MTVE-GRADE-1\n0\t550\tbom-dia\n550\t1440\tmix-brasil\n");
        Check(step(1,false).StartsWith("mix-brasil|"),"no premature reload");
        d.ReloadGrade(Console.WriteLine);string rev=d.GradeRevision;
        Check(rev.Length==64,"revision");
        Check(step(2,false).StartsWith("mix-brasil|bom-dia|"),"pending block");
        Check(step(3,true).StartsWith("bom-dia|none|"),"boundary");
        File.WriteAllText(live,"invalid\n");d.ReloadGrade(Console.WriteLine);
        Check(d.GradeRevision==rev,"invalid preserves last good");
        File.Delete(live);d.ReloadGrade(Console.WriteLine);
        Check(d.GradeRevision=="default"&&step(4,true).StartsWith("mix-brasil|"),"rollback");
        Console.WriteLine("GRADE RELOAD PASS: 7 checks");return 0;
    }
}
