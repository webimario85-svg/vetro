using System;
using System.Collections.Generic;
using System.Linq;
namespace OmegaTube.Ui {
internal static class MusicLiveQueue {
    // Only reorder the existing approved/legacy pool. Do not introduce IDs,
    // invent genre metadata, synthesize rankings or repeat consumed entries.
    internal static bool Fits(MusicClip clip,string block) {
        if(block=="mix-brasil") return clip.Region=="BR";
        if(block=="flashback") return clip.Year>=1980 && clip.Year<=2009;
        return true;
    }
    internal static void Prioritize(MusicClip[] clips,int start,string block,string previous) {
        if(clips==null || start<0 || start>=clips.Length) return;
        var remaining=clips.Skip(start).OrderBy(c=>Fits(c,block)?0:1).ToList();
        if(remaining.Count>1 && remaining[0].Id==previous) {
            // Prefer another matching track, then any different track.
            int replacement=remaining.FindIndex(1,c=>c.Id!=previous && Fits(c,block));
            if(replacement<0) replacement=remaining.FindIndex(1,c=>c.Id!=previous);
            if(replacement>=0) {
                var item=remaining[replacement]; remaining.RemoveAt(replacement); remaining.Insert(0,item);
            }
        }
        for(int i=0;i<remaining.Count;i++) clips[start+i]=remaining[i];
    }
}
}
