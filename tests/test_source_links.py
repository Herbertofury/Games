"""Independent storefront normalization fixtures; no provider requests."""
import pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from source_links import canonical_listing,normalized_links


class SourceLinkTests(unittest.TestCase):
    def test_malformed_or_unverified_authority_is_not_rewritten(self):
        for url in (
            'https://[broken/game',
            'https://example.invalid:abc/game',
            'https://example.invalid:99999/game',
            'https://example.invalid:8443/game',
            'https://[2001:db8::1]/game',
            'https://example.invalid\\game',
            'https://example.invalid/g\name',
            'https://example.invalid/a game',
            'https://user@example.invalid/game',
            None,
        ):
            with self.subTest(url=url):self.assertIsNone(canonical_listing(url))

    def test_valid_siblings_survive_bad_provider_urls(self):
        valid={'url':'https://www.gog.com:443/en/game/example?utm_source=ignored','kind':'store','verified':True,'sourceUrl':'https://example.invalid/evidence'}
        original=dict(valid)
        bad=[{'url':'https://[broken'},{'url':'https://example.invalid:invalid/game'},{'url':'https://example.invalid:8080/game'}]
        self.assertEqual(normalized_links(bad+[valid]),[{**valid,'url':'https://www.gog.com/en/game/example'}])
        self.assertEqual(valid,original)

    def test_normalizes_only_existing_known_provider_rules(self):
        self.assertEqual(canonical_listing('https://www.moddb.com/mods/example/reviews'),'https://www.moddb.com/mods/example')
        self.assertEqual(canonical_listing('https://dev.itch.io/game/devlog/1/news'),'https://dev.itch.io/game')
        self.assertEqual(canonical_listing('https://store.epicgames.com/en-US/p/example?campaign=alpha'),'https://store.epicgames.com/en-US/p/example?campaign=alpha')
        self.assertIsNone(canonical_listing('https://itch.io/games-like/123/example'))

if __name__=='__main__':unittest.main()
