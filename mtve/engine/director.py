"""Shadow broadcast director. Decisions only; never controls the player."""
from scheduler import block_at, plan
from grade_admin import resolve
from overlays import Arbiter

class Director:
    def __init__(self, grade=None):
        self.grade=grade
        self.arbiter=Arbiter()
        self.block=None
        self.pending_block=None
        self.clip=None
        self.last_now=-1
        self.last_shown={}
        self.shown=set()

    def target(self, local):
        return resolve(self.grade, local) if self.grade is not None else block_at(local)

    def step(self, *, local, now, clip, position, remaining, playing,
             transition=False, bumper=False, boundary=False, upcoming=False,
             weather=False, ranking_verified=False, approved=(), instance=None):
        if now<self.last_now: raise ValueError("monotonic clock required")
        self.last_now=now
        target=self.target(local)
        if self.block is None: self.block=target
        self.pending_block=target if target.key!=self.block.key else None
        approved=set(approved)
        insertion=None
        if boundary and not bumper and not transition and self.pending_block:
            self.block=self.pending_block
            self.pending_block=None
            slot="program:"+self.block.key
            if slot in approved: insertion=slot
        identity=(clip,instance)
        if identity!=self.clip:
            self.clip=identity
            self.shown.clear()
            self.arbiter.active=None
        available=set(approved)
        if not upcoming: available.discard("up-next")
        if not weather: available.discard("weather")
        if not ranking_verified or self.block.key!="top10": available.discard("countdown")
        if self.arbiter.active and self.arbiter.active.kind not in available:
            self.arbiter.active=None
        pending=[]
        if 1000<=position<10000 and "credits" not in self.shown: pending.append("credits")
        if position>=25000 and "up-next" not in self.shown and now-self.last_shown.get("up-next",-300000)>=300000: pending.append("up-next")
        if position>=30000 and "weather" not in self.shown and now-self.last_shown.get("weather",-900000)>=900000: pending.append("weather")
        if "countdown" not in self.shown: pending.append("countdown")
        previous=self.arbiter.active
        overlay=self.arbiter.step(now,playing and bool(clip),remaining,transition or boundary,bumper or bool(insertion),[k for k in pending if k in available])
        if overlay and self.arbiter.active is not previous:
            self.shown.add(overlay)
            self.last_shown[overlay]=now
        return dict(block=self.block.key,next_block=self.pending_block.key if self.pending_block else None,
                    insertion=insertion,overlay=overlay,
                    action="hold" if not playing or transition or bumper or boundary or insertion else "continue",live_queue_changed=False)

    def queue(self,catalog,allowed,local,history=(),count=10):
        return plan(catalog,allowed,local,history,count,selected_block=self.block or self.target(local))
