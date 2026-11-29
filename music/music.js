'use strict';
(function(root,factory){if(typeof module==='object'&&module.exports)module.exports=factory();else root.VetroMusic=factory();}(this,function(){
var clips=[
  {
    "id": "aXJ_Ub1xbhw",
    "artist": "Pitty",
    "title": "Admir\u00e1vel Chip Novo",
    "year": 2003,
    "region": "BR",
    "kind": "official-video",
    "source": "https://www.youtube.com/watch?v=aXJ_Ub1xbhw"
  },
  {
    "id": "j9tAJ3ZyLMY",
    "artist": "Skank",
    "title": "Vou Deixar",
    "year": 2003,
    "region": "BR",
    "kind": "official-video",
    "source": "https://www.youtube.com/watch?v=j9tAJ3ZyLMY"
  },
  {
    "id": "hTWKbfoikeg",
    "artist": "Nirvana",
    "title": "Smells Like Teen Spirit",
    "year": 1991,
    "region": "INT",
    "kind": "official-video",
    "source": "https://www.youtube.com/watch?v=hTWKbfoikeg"
  },
  {
    "id": "bx1Bh8ZvH84",
    "artist": "Oasis",
    "title": "Wonderwall",
    "year": 1995,
    "region": "INT",
    "kind": "official-video",
    "source": "https://www.youtube.com/watch?v=bx1Bh8ZvH84"
  },
  {
    "id": "eVTXPUF4Oz4",
    "artist": "Linkin Park",
    "title": "In The End",
    "year": 2001,
    "region": "INT",
    "kind": "official-video",
    "source": "https://www.youtube.com/watch?v=eVTXPUF4Oz4"
  },
  {
    "id": "NUTGr5t3MoY",
    "artist": "Green Day",
    "title": "Basket Case",
    "year": 1994,
    "region": "INT",
    "kind": "official-video",
    "source": "https://www.youtube.com/watch?v=NUTGr5t3MoY"
  },
  {
    "id": "C-u5WLJ9Yk4",
    "artist": "Britney Spears",
    "title": "...Baby One More Time",
    "year": 1998,
    "region": "INT",
    "kind": "official-video",
    "source": "https://www.youtube.com/watch?v=C-u5WLJ9Yk4"
  }
];
function valid(c){return c&&/^[A-Za-z0-9_-]{11}$/.test(c.id)&&c.kind==='official-video'&&c.year>=1990&&c.year<=2009&&(c.region==='BR'||c.region==='INT')&&c.source==='https://www.youtube.com/watch?v='+c.id;}
function shuffle(a,rng){var b=a.slice();for(var i=b.length-1;i>0;i--){var j=Math.floor(rng()*(i+1)),x=b[i];b[i]=b[j];b[j]=x;}return b;}
function queue(mode,rng){rng=rng||Math.random;var unique={},list=clips.filter(function(c){if(!valid(c)||unique[c.id]||(mode!=='all'&&c.region!==mode))return false;unique[c.id]=true;return true;});if(mode!=='all')return shuffle(list,rng);var br=shuffle(list.filter(function(c){return c.region==='BR';}),rng),intl=shuffle(list.filter(function(c){return c.region==='INT';}),rng),out=[];while(br.length||intl.length){if(br.length)out.push(br.shift());if(intl.length)out.push(intl.shift());}return out;}
function url(list){if(!list.length||!list.every(valid))throw Error('Invalid clip selection');return 'https://www.youtube.com/embed/'+list[0].id+'?autoplay=1&controls=1&playsinline=1&rel=0'+(list.length>1?'&playlist='+list.slice(1).map(function(c){return c.id;}).join(','):'');}
return {clips:clips,valid:valid,queue:queue,url:url};
}));