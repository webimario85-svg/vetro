"""Deterministic insertion arbitration; independent of stream provider."""
from dataclasses import dataclass

DURATIONS={"credits":10_000,"up-next":8_000,"weather":8_000,"countdown":5_000}
ORDER=("countdown","credits","up-next","weather")
@dataclass
class Overlay:
    kind:str
    until:int
class Arbiter:
    def __init__(self):
        self.active=None;self.last_now=-1
    def step(self,now,playing,remaining,transition=False,bumper=False,pending=()):
        if now<self.last_now:raise ValueError("monotonic clock required")
        self.last_now=now
        if transition or bumper or not playing or remaining<=200:
            self.active=None
            return None
        if self.active:
            if now>=self.active.until or remaining<self.active.until-now+200:
                self.active=None
            else:return self.active.kind
        for kind in ORDER:
            if kind in pending and remaining>=DURATIONS[kind]+1000:
                self.active=Overlay(kind,now+DURATIONS[kind])
                return kind
        return None
