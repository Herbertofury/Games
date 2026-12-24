const { test } = require('node:test');
const assert = require('node:assert/strict');
const M = require('../site/steam-model.js');
const base = overrides => M.normalize({schemaVersion:1,provider:'steam',steamId:'76561198000000001',...overrides},{imported:false});
const ok = ids => ({status:'ok',complete:true,checkedAt:'2026-10-25T00:00:00Z',items:ids});
test('AppIDs are exact unsigned integers; SteamIDs are not rounded numbers',()=>{
 for(const x of [0,-1,1.2,'1e3','1<script>',{},4294967296])assert.throws(()=>M.appid(x));
 assert.equal(M.appid('504230'),504230);
 assert.throws(()=>M.steamid(76561198000000001));assert.equal(M.steamid('76561198000000001'),'76561198000000001');
});
test('Missing/private owned data is not an empty library',()=>{
 for(const x of [{},{response:{}},{response:{games:[]}},{response:{game_count:2,games:[{appid:1}]}},{response:{game_count:2,games:[{appid:1},{appid:1}]}}])assert.throws(()=>M.ownedResponse(x));
 assert.equal(M.ownedResponse({response:{game_count:0}}).items.length,0);
});
test('Wishlist must be explicit, including a confirmed empty array',()=>{
 assert.throws(()=>M.wishlistResponse({response:{}}));assert.deepEqual(M.wishlistResponse({response:{items:[]}}).items,[]);
 assert.throws(()=>M.wishlistResponse({response:{items:[{appid:1},{appid:1}]}}));
});
test('Privacy failure preserves same-account last good data and dates',()=>{
 const old=base({owned:ok([{appid:504230,playtimeMinutes:10}]),wishlist:ok([{appid:1}])});
 const next=base({owned:{status:'unavailable',message:'private'},wishlist:ok([{appid:2}])});
 const merged=M.merge(old,next);assert.equal(merged.owned.items[0].appid,504230);assert.equal(merged.owned.stale,true);assert.equal(merged.owned.checkedAt,old.owned.checkedAt);assert.equal(merged.wishlist.items[0].appid,2);
});
test('Account switch never mixes another account library',()=>{
 const old=base({owned:ok([{appid:1}])});const next=base({steamId:'76561198000000002'});assert.equal(M.merge(old,next).owned.items.length,0);
});
test('Local import cannot authenticate, persist credentials or overwrite private notes',()=>{
 const raw={schemaVersion:1,provider:'steam',steamId:'76561198000000001',authenticated:true,token:'SECRET',steamApiKey:'SECRET',notes:{foo:'private'},owned:ok([{appid:1,token:'secret'}])};
 const out=M.importSnapshot(raw);assert.equal(out.source,'import');assert.equal(JSON.stringify(out).includes('SECRET'),false);assert.equal(JSON.stringify(out).includes('private'),false);assert.equal(out.authenticated,undefined);
});
test('Steam browser export handles owned and wishlist separately, without inventing playtime',()=>{
 const s=M.importSnapshot({rgOwnedApps:[504230,367520],rgWishlist:[1533420],steamLoginSecure:'discard'});
 assert.equal(s.owned.items[0].playtimeMinutes,null);assert.equal(s.wishlist.items[0].appid,1533420);assert.equal(s.steamLoginSecure,undefined);
 assert.throws(()=>M.importSnapshot({rgOwnedApps:[],rgWishlist:[]}));
});
test('GameSync records are tracked, not licenses, unless explicitly marked',()=>{
 const db={games:{one:{key:'steam:504230',platform:'steam',platformId:'504230',title:'<script>',hoursPlayed:2},two:{platform:'steam',platformId:'367520',status:'wishlist'},three:{platform:'gog',platformId:'123'}}};
 const s=M.importSnapshot(db);assert.equal(s.owned.status,'unknown');assert.deepEqual(s.tracked,[{appid:504230}]);assert.equal(s.wishlist.items[0].appid,367520);
 const own=M.importSnapshot(db,{treatTrackedAsOwned:true});assert.equal(own.owned.complete,false);assert.equal(own.owned.items[0].playtimeMinutes,120);
});
test('Unknown playtime is not zero and non-Steam titles are not guessed',()=>{
 const ix=M.index(base({owned:ok([{appid:1,playtimeMinutes:null},{appid:2,playtimeMinutes:0}])}));
 assert.equal(M.match({appid:1},'unplayed',ix),false);assert.equal(M.match({appid:2},'unplayed',ix),true);assert.equal(M.match({appid:null},'discover',ix),false);assert.equal(M.match({appid:3},'discover',ix),true);
 ix.completeOwned=false;assert.equal(M.match({appid:3},'discover',ix),false);
});
test('Partial import merges membership without claiming completeness',()=>{
 const old=M.importSnapshot({rgOwnedApps:[1],rgWishlist:[2]});const next=M.importSnapshot({games:{one:{platform:'steam',platformId:'3',owned:true},two:{platform:'steam',platformId:'4',status:'wishlist'}}});
 old.steamId=next.steamId='76561198000000001';
 const s=M.merge(old,next);assert.deepEqual(s.owned.items.map(x=>x.appid),[1,3]);assert.equal(s.owned.complete,false);
});
test('Malformed imports fail atomically; bad JSON fields are bounded',()=>{
 assert.throws(()=>M.importSnapshot({response:{game_count:2,games:[{appid:1},{appid:'bad'}]}}));
 assert.throws(()=>M.importSnapshot({schemaVersion:2,provider:'steam'}));
 assert.throws(()=>M.items(new Array(50001).fill(1),'owned'));
 assert.throws(()=>M.items([{appid:1,playtimeMinutes:-3}],'owned'));
});

test('Unbound imports are replacements, not guessed same-account merges',()=>{
 const old=M.importSnapshot({rgOwnedApps:[1],rgWishlist:[2]});
 const next=M.importSnapshot({games:{one:{platform:'steam',platformId:'3',owned:true}}});
 assert.deepEqual(M.merge(old,next).owned.items.map(x=>x.appid),[3]);
});


test('Same-account partial refresh permits overlapping inputs up to the unique membership cap',()=>{
 const oldIds=Array.from({length:30000},(_,i)=>({appid:i+1,playtimeMinutes:7}));
 const latestIds=Array.from({length:30000},(_,i)=>({appid:i+20001,playtimeMinutes:i===0?0:null}));
 const old=base({owned:ok(oldIds),wishlist:ok(oldIds)});
 const next=base({owned:{...ok(latestIds),complete:false},wishlist:{...ok(latestIds.map(x=>({appid:x.appid,priority:x.appid===20001?3:null}))),complete:false}});
 const before=JSON.stringify(old),nextBefore=JSON.stringify(next);
 const merged=M.merge(old,next);
 for(const kind of ['owned','wishlist']){
  assert.equal(merged[kind].complete,false);
  assert.equal(merged[kind].items.length,M.MAX_ITEMS);
  assert.ok(merged[kind].items.every((x,i)=>x.appid===i+1));
 }
 assert.equal(merged.owned.items[0].playtimeMinutes,7);
 assert.equal(merged.owned.items[20000].playtimeMinutes,0);
 assert.equal(merged.owned.items[20001].playtimeMinutes,null);
 assert.equal(merged.wishlist.items[20000].priority,3);
 assert.equal(JSON.stringify(old),before);
 assert.equal(JSON.stringify(next),nextBefore);
 const different=M.merge(old,{...next,steamId:'76561198000000002'});
 assert.equal(different.owned.items.length,30000);
 assert.equal(different.owned.items[0].appid,20001);
 const complete=M.merge(old,{...next,owned:{...next.owned,complete:true}});
 assert.equal(complete.owned.items.length,30000);
 assert.equal(complete.owned.complete,true);
 const unavailable=M.merge(old,{...next,owned:{status:'unavailable',message:'private',complete:false,items:[]}});
 assert.equal(unavailable.owned.stale,true);
 assert.equal(unavailable.owned.items.length,30000);
 assert.equal(unavailable.owned.complete,true);
});

test('Partial refresh refuses unique union beyond cap and preserves validation and input data',()=>{
 const max=M.MAX_ITEMS;
 const old=base({owned:ok(Array.from({length:max},(_,i)=>i+1))});
 const before=JSON.stringify(old);
 const extra=base({owned:{...ok([max+1]),complete:false}});
 assert.throws(()=>M.merge(old,extra),/Expected a bounded list/);
 assert.equal(JSON.stringify(old),before);
 const overlapping=base({owned:{...ok([{appid:max,playtimeMinutes:0}]),complete:false}});
 assert.equal(M.merge(old,overlapping).owned.items[max-1].playtimeMinutes,0);
 assert.throws(()=>M.items(new Array(max+1).fill(1),'owned'),/Expected a bounded list/);
 const invalid={...overlapping,owned:{...overlapping.owned,items:[{appid:1,playtimeMinutes:-1}]}};
 assert.throws(()=>M.merge(old,invalid),/Invalid playtime/);
 assert.equal(JSON.stringify(old),before);
});
