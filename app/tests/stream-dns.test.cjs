'use strict';
const assert=require('assert'), p=require('../service/stream-dns').preview;
const result=p('! comment\n||ad.example.com^\n0.0.0.0 track.example.com\n@@||allow.example.com^\n||allow.example.com^\n||x.allow.example.com^\n*.example.com\nsvdca.samsungqbe.com\nAD.EXAMPLE.COM\n', ['old.example.com']);
assert.deepStrictEqual(result.domains,['old.example.com','ad.example.com','track.example.com']);
assert.equal(result.ignored,5);
assert.throws(()=>p('x'.repeat(65537),[]));
assert.throws(()=>p('', ['svdca.samsungqbe.com']));
console.log('PASS stream DNS preview: exact hosts, protected names, exceptions, limits, no automatic application');
