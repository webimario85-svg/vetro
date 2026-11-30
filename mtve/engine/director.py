"""Shadow broadcast director: decisions only, no player or provider side effects."""
from scheduler import block_at, plan
from overlays import Arbiter

class Director:
    def __init__(self):
        self.arbiter=Arbiter()
        self.block=None
        self.pending_block=None
        self.clip=None
        self.last_now=-1
        self.last_shown={}
        self.shown=set()

    def step(self, *, local, now, clip, position, remaining, playing,
             transition=False, bumper=False, boundary=False, upcoming=False,
             weather=False, ranking_verified=False, approved=()):
        if now<self.last_now: raise ValueError("monotonic clock required")
        self.last_now=now
        target=block_at(local).key
        if self.block is None: self.block=target
        self.pending_block=target if target!=self.block else None
        approved=set(approved)
        insertion=None
        if boundary and self.pending_block:
            self.block=self.pending_block
            self.pending_block=None
            slot="program:"+self.block
            if slot in approved: insertion=slot
        if clip!=self.clip:
            self.clip=clip
            self.shown.clear()
            self.arbiter.active=None
        pending=[]
        if position>=1000 and "credits" not in self.shown: pending.append("credits")
        if position>=25000 and upcoming and "up-next" not in self.shown and now-self.last_shown.get("up-next",-300000)>=300000: pending.append("up-next")
        if position>=30000 and weather and "weather" not in self.shown and now-self.last_shown.get("weather",-900000)>=900000: pending.append("weather")
        if ranking_verified and self.block=="top10" and "countdown" not in self.shown: pending.append("countdown")
        previous=self.arbiter.active
        overlay=self.arbiter.step(now,playing and bool(clip),remaining,transition or boundary,bumper or bool(insertion),[k for k in pending if k in approved])
        if overlay and self.arbiter.active is not previous:
            self.shown.add(overlay)
            self.last_shown[overlay]=now
        return dict(block=self.block,next_block=self.pending_block,insertion=insertion,overlay=overlay,
                    action="hold" if not playing or transition or bumper else "continue",live_queue_changed=False)

    def queue(self,catalog,allowed,local,history=(),count=10):
        return plan(catalog,allowed,local,history,count)
