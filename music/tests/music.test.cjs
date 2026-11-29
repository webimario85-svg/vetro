'use strict';
const assert=require('assert'),m=require('../music');
assert.ok(m.clips.every(m.valid));assert.equal(new Set(m.clips.map(c=>c.id)).size,m.clips.length);
for(const mode of ['all','BR','INT']){const q=m.queue(mode,()=>0.42);assert.ok(q.length);assert.equal(new Set(q.map(c=>c.id)).size,q.length);assert.ok(mode==='all'||q.every(c=>c.region===mode));assert.ok(m.url(q).startsWith('https://www.youtube.com/embed/'));}
assert.equal(m.queue('all',()=>0.42)[0].region,'BR');assert.equal(m.queue('all',()=>0.42)[1].region,'INT');assert.throws(()=>m.url([{id:"bad'"}]));assert.throws(()=>m.url([]));
console.log('PASS Vetro Music: curated official-video IDs, era, unique shuffled queues and HTTPS official player');
