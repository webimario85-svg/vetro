'use strict';
// Import only exact host candidates; no third-party lists are redistributed.
var dns = require('./local-dns.js');
function preview(text, current) {
    if (typeof text !== 'string' || text.length > 65536) throw Error('List exceeds 64 KiB');
    var domains = dns.validate(current || []), added = [], ignored = 0, exceptions = [], lines = text.split(/\r?\n/);
    lines.forEach(function (line) {
        var m = /^@@\|\|([a-z0-9.-]+)\^$/i.exec(line.trim());
        if (m) exceptions.push(m[1].toLowerCase());
    });
    lines.forEach(function (line) {
        line = line.trim();
        if (!line || /^[#!\[]/.test(line)) return;
        var m = /^(?:\|\|([a-z0-9.-]+)\^|(?:0\.0\.0\.0|127\.0\.0\.1|::)\s+([a-z0-9.-]+)|([a-z0-9.-]+))$/i.exec(line);
        if (!m) { ignored++; return; }
        var host = (m[1] || m[2] || m[3]).toLowerCase();
        if (exceptions.some(function (e) { return host === e || host.slice(-e.length-1) === '.'+e; })) { ignored++; return; }
        try { dns.validate([host]); } catch (e) { ignored++; return; }
        if (domains.indexOf(host) >= 0) return;
        if (domains.length >= 500) { ignored++; return; }
        domains.push(host); added.push(host);
    });
    return {domains: domains, added: added, ignored: ignored};
}
module.exports = {preview: preview};
