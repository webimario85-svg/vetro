import unittest
from datetime import datetime, timezone, timedelta
from director import Director

class DirectorTests(unittest.TestCase):
    def setUp(self): self.d=Director()
    def step(self,h=9,now=1000,**kw):
        args=dict(local=datetime(2026,11,30,h,tzinfo=timezone(timedelta(hours=-3))),now=now,clip="a",position=1000,remaining=60000,playing=True,approved=("credits","up-next","weather","program:disk","countdown"))
        args.update(kw)
        return self.d.step(**args)
    def test_boundary(self):
        self.step()
        self.assertEqual(self.step(h=12,now=2000)["block"],"mix-brasil")
        r=self.step(h=12,now=3000,boundary=True)
        self.assertEqual((r["block"],r["insertion"],r["overlay"]),("disk","program:disk",None))
    def test_no_unapproved(self):
        self.assertIsNone(self.step(approved=())["overlay"])
        self.assertIsNone(self.step(h=12,now=2000,boundary=True,approved=())["insertion"])
    def test_credits_once(self):
        self.assertEqual(self.step()["overlay"],"credits")
        self.assertIsNone(self.step(now=12000)["overlay"])
    def test_transition(self):
        self.step()
        self.assertIsNone(self.step(now=2000,transition=True)["overlay"])
    def test_rank(self):
        self.assertEqual(self.step(h=18)["overlay"],"credits")
        self.assertEqual(self.step(h=18,now=12000,ranking_verified=True)["overlay"],"countdown")
    def test_cooldown(self):
        self.assertEqual(self.step(position=30000,upcoming=True,approved=("up-next",))["overlay"],"up-next")
        self.assertIsNone(self.step(now=20000,clip="b",position=30000,upcoming=True,approved=("up-next",))["overlay"])
    def test_no_live_mutation(self):
        self.assertFalse(self.step()["live_queue_changed"])
    def test_short_remaining(self):
        self.assertIsNone(self.step(remaining=500)["overlay"])
    def test_clock(self):
        self.step()
        with self.assertRaises(ValueError): self.step(now=0)
