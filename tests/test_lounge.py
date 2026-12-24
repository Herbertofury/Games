import copy,hashlib,json,pathlib,subprocess,unittest
R=pathlib.Path(__file__).resolve().parents[1]
class LoungeTests(unittest.TestCase):
 def test_exact_catalog_is_preserved(self):
  c=json.loads((R/'data/catalog.json').read_text())
  rows=c['items']
  self.assertEqual(len(rows),1853)
  self.assertEqual(len({g['id'] for g in rows}),1853)
  digest=lambda items:hashlib.sha256(json.dumps(items,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
  expected='388a4493636d5ede8b60edd959061543f6b77dfafe98941fe12547b5eeba7438'
  self.assertEqual(c['build']['datasetHash'],expected)
  self.assertEqual(digest(rows),expected)
  # Invert the exact current Yoshi source corrections before checking the #19 seal.
  games=copy.deepcopy(rows)
  yoshi=next(g for g in games if g['id']=='external:yoshi-mysterious-book')
  source='https://www.nintendo.com/us/store/products/yoshi-and-the-mysterious-book-switch-2/'
  old_asset='74720e9755d3cc39e312e33d6c985a815ed352217cbcdeeaeabb98387767c82f'
  new_asset='d2b11f86775f1c75383f6ac30aa63ca8b2ee2f70f5d977aed0216b7b299f1ce2'
  def urls(transform):
   prefix='https://assets.nintendo.com/image/upload/'+transform+'/store/software/switch2/70010000119859/'
   return prefix+old_asset,prefix+new_asset
  primary=urls('c_fill,w_1200/q_auto/f_auto/dpr_2.0')
  gallery=((0,urls('ar_16:9,b_auto:border,c_lpad/b_white/f_auto/q_auto/dpr_2.0')),(7,urls('ar_16:9,c_lpad,w_1240/b_white/f_auto/q_auto')))
  proof=json.loads((R/'data/platformers-image-repair-receipt.json').read_text())['imageRepairs']['external:yoshi-mysterious-book']
  self.assertEqual((proof['sourceUrl'],proof['previousImage'],proof['image']),(source,*primary))
  self.assertEqual([(u['previous'],u['current']) for u in proof['urls']],[primary,*[pair for _,pair in gallery]])
  self.assertEqual((yoshi['primaryUrl'],yoshi['image']),(source,primary[1]))
  trailers=[t for t in yoshi['trailers'] if t.get('sourceUrl')==source and t.get('poster')==primary[1]]
  self.assertEqual(len(trailers),1)
  yoshi['image']=primary[0]
  trailers[0]['poster']=primary[0]
  for index,(previous,current) in gallery:
   shot=yoshi['screenshots'][index]
   self.assertEqual((shot['sourceUrl'],shot['src'],shot['thumbnail']),(source,current,current))
   shot['src']=shot['thumbnail']=previous
  self.assertEqual(digest(games),'10436666a4113d401bea7bdf237e58289b0a1bf47263fb517d2f16a46cdb285a')
  # Preserve the earlier whole-catalog seal, permitting only the two proven #18 URL corrections.
  orbitals=next(g for g in games if g['id']=='external:orbitals')
  previous='https://assets.nintendo.com/image/upload/c_fill,w_1200/q_auto/f_auto/dpr_2.0/store/software/switch2/70010000098973/4c02a7ceaaacde0b7f51cde1e58b3b575ff2ed94a7c7530e4631b40d0f26413d'
  current='https://assets.nintendo.com/image/upload/ar_16%3A9%2Cc_lpad%2Cw_1240/b_white/f_auto/q_auto/store/software/switch2/70010000098973/7f550aa4329acbc1b590f952413b4d680caaf054ac49635971ff1234503f554a'
  source='https://www.nintendo.com/us/store/products/orbitals-switch-2/'
  receipt=json.loads((R/'data/party-media-receipt.json').read_text())['imageRepairs']['external:orbitals']
  self.assertEqual((receipt['previousImage'],receipt['image'],receipt['sourceUrl']),(previous,current,source))
  self.assertEqual((orbitals['primaryUrl'],orbitals['image']),(source,current))
  trailers=[t for t in orbitals['trailers'] if t.get('poster')==current and t.get('sourceUrl')==source]
  self.assertEqual(len(trailers),1)
  orbitals['image']=previous
  trailers[0]['poster']=previous
  # The inverse must recover the historical seal across all 1,853 records, not merely the Orbitals row.
  self.assertEqual(digest(games),'88eec2bff7c178dae87ed890c35b83001f0e9241f9a8d61acfaa192f763ba794')
 def test_all_old_genres_are_intact(self):
  c=json.loads((R/'data/catalog.json').read_text());self.assertEqual(c['build']['hubCounts'],{'Boomer shooters':150,'Couch co-op & party':339,'Metroidvanias':430,'Minecraft-like worlds':82,'Platformers':439,'Real-time strategy':130,'Roguelites':198,'Survival':299})
 def test_number_formatter_equivalence(self):
  js="const a=new Intl.NumberFormat('en-US',{notation:'compact',maximumFractionDigits:1});for(const n of [0,null,1,12,999,1000,1234,15350,1e6,2e9,-10]){const old=new Intl.NumberFormat('en-US',{notation:'compact',maximumFractionDigits:1}).format(n||0);if(old!==a.format(n||0))throw Error(n);}"
  subprocess.run(['node','-e',js],check=True)
 def test_native_game_and_presentation_are_packaged(self):
  h=(R/'dist/index.html').read_text();self.assertIn('installDesktopArcade',h);self.assertIn('installLounge',h);self.assertIn('SNACKBALL.exe',h);self.assertNotIn('/*__APP__*/',h)
 def test_storage_namespaces_are_preserved(self):
  self.assertIn("const KEY='games.library.v1'",(R/'site/app.js').read_text());self.assertIn('games.lounge.v2',(R/'site/lounge.js').read_text());self.assertIn('games.snackball.v1',(R/'site/arcade.js').read_text())
 def test_no_remote_arcade_dependencies(self):
  text=(R/'site/arcade.js').read_text();self.assertNotIn('https://',text);self.assertNotIn('fetch(',text);self.assertNotIn('eval(',text)
 def test_complete_render_remains(self):self.assertIn('filtered.map(card)',(R/'site/app.js').read_text())
 def test_new_wiki_page_is_present(self):self.assertTrue((R/'wiki/Games-Lounge.md').exists());self.assertIn('Games-Lounge',(R/'wiki/_Sidebar.md').read_text())
if __name__=='__main__':unittest.main()
