using System;
using System.IO;
using System.Linq;
using OmegaTube.Ui;
class DirectorParity {
    static int Main(string[] args) {
        var director=new MusicDirectorShadow(Path.Combine(args[0],"grade.tsv"));int n=0;
        foreach(var line in File.ReadLines(Path.Combine(args[0],"trace.tsv"))) {
            var f=line.Split('\t'); bool B(int i)=>f[i]=="1";
            var got=director.Step(int.Parse(f[0]),long.Parse(f[1]),f[2],int.Parse(f[3]),long.Parse(f[4]),long.Parse(f[5]),B(6),B(7),B(8),B(9),B(10),B(11),B(12),f[13].Split(new[]{','},StringSplitOptions.RemoveEmptyEntries));
            if(got!=f[14]) {Console.Error.WriteLine("Mismatch "+n+" "+got+" != "+f[14]);return 1;} n++;
        }
        if(n!=1000)return 2;
        try { MusicDirectorShadow.LoadGrade(new[]{"MTVE-GRADE-1","0\t10\thits"});return 3; } catch(FormatException) {}
        Console.WriteLine("PARITY PASS: "+n+" steps, invalid grade rejected");return 0;
    }
}
