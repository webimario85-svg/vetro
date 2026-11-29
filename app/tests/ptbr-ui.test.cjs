'use strict';
const assert=require('assert'), pt=require('../service/ptbr-ui')();
assert.ok(Object.keys(pt.words).length>=100);
assert.equal(pt.translate(' Quick settings '),' Configura\u00e7\u00f5es r\u00e1pidas ');
assert.equal(pt.translate('Netflix'),'Netflix');
assert.equal(pt.translate('com.samsung.tv.store'),'com.samsung.tv.store');
assert.equal(pt.translate('toString'),'toString');
assert.equal(pt.translate(pt.translate('Quick settings')),pt.translate('Quick settings'));
const html=require('../service/dashboard')();
const scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
assert.equal(scripts.length,1);
new (require('vm').Script)(scripts[scripts.length-1][1]);
console.log('PASS Portuguese UI dictionary and script syntax');

// Minimal DOM model: verify only presentation is translated.
function element(tag,attrs,children){
    attrs=attrs||{}; children=children||[];
    const node={nodeType:1,tagName:tag,parentElement:null,firstChild:children[0]||null,
        hasAttribute:k=>Object.prototype.hasOwnProperty.call(attrs,k),
        getAttribute:k=>attrs[k],setAttribute:(k,v)=>{attrs[k]=v;}};
    children.forEach((c,i)=>{c.parentElement=node;c.nextSibling=children[i+1]||null;});
    return node;
}
const text=s=>({nodeType:3,nodeValue:s});
const label=text('Quick settings'), raw=text('Settings'), option=text('Standard'), safeOption=text('Standard'), app=text('Home');
const body=element('BODY',{},[element('H1',{},[label]),element('CODE',{},[raw]),
    element('OPTION',{},[option]),element('OPTION',{value:'standard'},[safeOption]),
    element('BUTTON',{'data-app':'com.example.app'},[app])]);
const doc={body:body,documentElement:{}};
pt.install(doc);
assert.equal(doc.documentElement.lang,'pt-BR');
assert.equal(label.nodeValue,'Configura\u00e7\u00f5es r\u00e1pidas');
assert.equal(raw.nodeValue,'Settings');
assert.equal(option.nodeValue,'Standard');
assert.equal(safeOption.nodeValue,'Padr\u00e3o');
assert.equal(app.nodeValue,'Home');
console.log('PASS PT-BR DOM: code, app names and implicit form values preserved');
