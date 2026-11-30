using System;
namespace OmegaTube.Ui {
internal sealed class MusicDirectorShadow {
    private string block, clip, last;
    private bool credits, next, weather;
    private long nextAt=-300000, weatherAt=-900000, until;
    private string overlay;
    private readonly System.Diagnostics.Stopwatch clock=System.Diagnostics.Stopwatch.StartNew();
    internal static string Block(int h) {
        return h<6?"madrugada":h<9?"bom-dia":h<12?"mix-brasil":h<14?"disk":h<18?"hits":h<19?"top10":h<22?"flashback":"volume";
    }
    internal void Observe(string id,long position,long remaining,bool playing,bool covered,bool upcoming) {
        long now=clock.ElapsedMilliseconds;
        string target=Block(DateTime.UtcNow.AddHours(-3).Hour);
        if(block==null || clip!=id) {
            block=target; clip=id; credits=next=weather=false; overlay=null;
        }
        if(!playing || covered || remaining<=200) overlay=null;
        else {
            if(overlay!=null && (now>=until || remaining<until-now+200)) overlay=null;
            if(overlay==null) {
                if(!credits && position>=1000 && remaining>=11000) {overlay="credits";credits=true;until=now+10000;}
                else if(!next && upcoming && position>=25000 && remaining>=9000 && now-nextAt>=300000) {overlay="up-next";next=true;nextAt=now;until=now+8000;}
                else if(!weather && position>=30000 && remaining>=9000 && now-weatherAt>=900000) {overlay="weather-candidate";weather=true;weatherAt=now;until=now+8000;}
            }
        }
        string state=block+" pending="+(target==block?"none":target)+" overlay="+(overlay??"none");
        if(state!=last) {NativeCore.Log("MTVE director shadow "+state);last=state;}
    }
}
}
