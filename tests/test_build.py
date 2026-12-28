import importlib.util
import json
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("simpsons_build", ROOT / "scripts" / "build.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)

API_FILES = {
    "episodes.json", "seasons.json", "movies.json", "shorts.json",
    "music-videos.json", "promotions.json", "commercials.json", "specials.json",
    "production.json", "tvdb.json", "tmdb.json", "imdb.json", "wikidata.json",
}


class ApiBuildTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name)

    def source(self, records, name="data"):
        source = self.work / name
        for dataset in build.SOURCE_CATEGORIES:
            (source / dataset).mkdir(parents=True)
        for dataset, record in records:
            (source / dataset / f"{record['id']}.json").write_text(
                json.dumps(record, ensure_ascii=False), encoding="utf-8"
            )
        return source

    def parse(self, record, dataset="episodes", filename=None, raw=None, as_of=None):
        path = self.work / (filename or f"{record['id']}.json")
        path.write_text(raw if raw is not None else json.dumps(record), encoding="utf-8")
        return build.parse_record(path, dataset, as_of=as_of)

    def test_canonical_dataset_builds_and_has_integral_public_contract(self):
        out = self.work / "v2"
        count = build.build(ROOT / "data", out)
        datasets = {}
        for dataset, filename in build.DATASETS.items():
            records = json.loads((out / filename).read_text(encoding="utf-8"))
            self.assertTrue(all(key == record["id"] for key, record in records.items()))
            datasets[dataset] = records
        self.assertEqual(count, sum(map(len, datasets.values())))
        self.assertEqual(datasets["movies"]["movie-2007"]["external_ids"],
                         {"tvdb_episode": 355231, "tvdb_movie": 795, "tmdb_movie": 35,
                          "wikidata": "Q182254", "imdb": "tt0462538"})
        self.assertEqual(datasets["movies"]["movie-2027"]["external_ids"],
                         {"tmdb_movie": 1554353, "wikidata": "Q136401922", "imdb": "tt38561132"})
        self.assertEqual(datasets["episodes"]["s01e01"]["external_ids"]["tmdb_episode"], 62228)
        self.assertEqual(datasets["episodes"]["s04e09"]["external_ids"]["wikidata"], "Q277882")
        self.assertEqual(datasets["music-videos"]["deep-deep-trouble"]["external_ids"]["imdb"], "tt6143884")
        self.assertEqual(datasets["episodes"]["sdpe01"]["external_ids"]["tmdb_movie"], 1399914)
        self.assertEqual(datasets["specials"]["the-simpsons-yule-log"]["external_ids"]["tmdb_movie"], 1603284)
        for short_id, episode_id in {
            "apocalypse-doh": 6646899, "sugar-high": 6649251,
            "multiplidiocy": 6649253, "the-incredible-bulk": 6649255,
        }.items():
            self.assertEqual(datasets["promotions"][short_id]["external_ids"]["tmdb_episode"],
                             episode_id)
        self.assertNotIn("tmdb_episode", datasets["music-videos"]["te-deseo-lo-mejor"]["external_ids"])
        self.assertNotIn("tmdb_movie", datasets["music-videos"]["te-deseo-lo-mejor"]["external_ids"])
        self.assertEqual(datasets["music-videos"]["do-the-bartman"]["original_air_date"], "1990-12-06")
        self.assertEqual(datasets["music-videos"]["deep-deep-trouble"]["original_air_date"], "1991-03-07")
        self.assertEqual(datasets["shorts"]["the-longest-daycare"]["category"], "theatrical")
        self.assertEqual(datasets["promotions"]["sugar-high"]["category"], "fortnite")
        self.assertEqual({ident for ident in datasets["episodes"] if ident.startswith("sdpe")},
                         {f"sdpe{number:02d}" for number in range(1, 7)})
        self.assertFalse((out / "disney-plus-episodes.json").exists())
        self.assertFalse((out / "shorts").exists())

        manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["api_version"], 2)
        self.assertEqual(set(manifest["files"]), API_FILES)
        for filename, digest in manifest["files"].items():
            self.assertEqual(digest, sha256((out / filename).read_bytes()).hexdigest())

        for scheme in build.SCHEMES:
            lookup = json.loads((out / f"{scheme}.json").read_text(encoding="utf-8"))
            expected = {}
            for dataset, records in datasets.items():
                for record in records.values():
                    values = (record.get("production_codes", []) +
                              ([record["production_code"]] if "production_code" in record else [])
                              if scheme == "production" else
                              [str(value) for key, value in record.get("external_ids", {}).items()
                               if key == scheme or key.startswith(scheme + "_")])
                    for value in filter(None, values):
                        self.assertNotIn(value, expected)
                        expected[value] = {"dataset": dataset, "id": record["id"]}
            self.assertEqual(lookup, expected)

        openapi = json.loads((out / "openapi.json").read_text(encoding="utf-8"))
        self.assertEqual(openapi["openapi"], "3.0.3")
        self.assertEqual(set(openapi["paths"]),
                         {f"/v2/{filename}" for filename in API_FILES | {"manifest.json"}})
        schemas = openapi["components"]["schemas"]
        self.assertEqual(set(schemas["ExternalIds"]["properties"]), build.EXTERNAL_ID_KEYS)
        self.assertIn("Source", schemas)
        self.assertIn("Release", schemas)
        self.assertNotIn("status", schemas["Release"]["properties"])
        self.assertEqual(openapi["paths"]["/v2/movies.json"]["get"]["responses"]["200"]
                         ["content"]["application/json"]["schema"]["additionalProperties"],
                         {"$ref": "#/components/schemas/CanonicalRecord"})
        self.assertEqual((out / "openapi.json").read_bytes(),
                         (out.parent / "openapi.json").read_bytes())

    def test_synthetic_build_derives_fields_lookups_and_deterministic_output(self):
        source = self.source([
            ("episodes", {
                "id": "s01e02", "titles": {"en": "Second"},
                "releases": [{"language": "fr-CA", "country": "CA"}],
            }),
            ("episodes", {
                "id": "s01e01", "titles": {"en": "First"}, "production_code": "CODE-A",
                "external_ids": {"tvdb_episode": 123, "tmdb_episode": 456, "wikidata": "Q886",
                                 "imdb": "tt0000001"},
                "sources": [{"publisher": "Example Gazette", "title": "First announced",
                             "type": "news_article", "url": "https://example.org/first",
                             "accessed_at": "2026-12-13", "published_at": "2025-05",
                             "supports": ["English title", "US release date"]}],
                "releases": [
                    {"language": "en", "date": "2025-05-02", "country": "US"},
                    {"language": "en", "date": "2025-05-01", "country": "CA"},
                ],
            }),
            ("episodes", {
                "id": "sdpe01", "titles": {"en": "Combined"},
                "production_codes": ["CODE-B", "CODE-C"], "overall_numbers": [1, 2],
            }),
            ("shorts/tracey-ullman", {
                "id": "SYN-1", "titles": {"en": "Short"}, "production_code": "SYN-1",
            }),
        ])
        out = self.work / "dist" / "v2"
        self.assertEqual(build.build(source, out), 4)
        episodes = json.loads((out / "episodes.json").read_text(encoding="utf-8"))
        self.assertEqual(list(episodes), ["s01e01", "s01e02", "sdpe01"])
        self.assertEqual(episodes["s01e01"]["original_air_date"], "2025-05-01")
        self.assertNotIn("original_air_date", episodes["s01e02"])
        self.assertEqual(episodes["s01e01"]["sources"][0]["supports"],
                         ["English title", "US release date"])
        production = json.loads((out / "production.json").read_text(encoding="utf-8"))
        self.assertEqual(production["CODE-C"],
                         {"dataset": "episodes", "id": "sdpe01"})
        self.assertEqual(production["SYN-1"],
                         {"dataset": "shorts", "id": "SYN-1"})
        for scheme, key in (("tvdb", "123"), ("tmdb", "456"), ("imdb", "tt0000001"),
                            ("wikidata", "Q886")):
            self.assertEqual(json.loads((out / f"{scheme}.json").read_text(encoding="utf-8"))[key],
                             {"dataset": "episodes", "id": "s01e01"})
        first = {p.relative_to(out.parent).as_posix(): p.read_bytes()
                 for p in out.parent.rglob("*") if p.is_file()}
        build.build(source, out)
        self.assertEqual(first, {p.relative_to(out.parent).as_posix(): p.read_bytes()
                                 for p in out.parent.rglob("*") if p.is_file()})

    def test_duplicate_external_ids_fail_before_output_is_replaced(self):
        for scheme, field in (("production", "production_code"), ("tvdb", "tvdb_episode"),
                              ("tmdb", "tmdb_episode"), ("wikidata", "wikidata"),
                              ("imdb", "imdb")):
            with self.subTest(scheme=scheme):
                duplicate = ({field: "SAME"} if scheme == "production" else
                             {"external_ids": {field: {"imdb": "tt9999999", "wikidata": "Q999"}.get(field, 999)}})
                source = self.source([
                    ("episodes", {"id": "s01e01", "titles": {"en": "A"}, **duplicate}),
                    ("episodes", {"id": "s01e02", "titles": {"en": "B"}, **duplicate}),
                ], name=f"duplicate-{scheme}")
                out = self.work / f"output-{scheme}" / "v2"
                out.mkdir(parents=True)
                sentinel = out / "sentinel"
                sentinel.write_text("preserve", encoding="utf-8")
                with self.assertRaisesRegex(build.ValidationError, "Duplicate"):
                    build.build(source, out)
                self.assertEqual(sentinel.read_text(encoding="utf-8"), "preserve")

    def test_relocated_sources_use_canonical_aggregates_and_lookup_targets(self):
        source = self.source([
            ("episodes", {"id": "sdpe01", "titles": {"en": "Exclusive"},
                          "external_ids": {"tmdb_movie": 1}}),
            ("shorts/theatrical", {"id": "theatrical-short", "titles": {"en": "Short"},
                                   "external_ids": {"tmdb_movie": 2}}),
            ("music-videos", {"id": "music-video", "titles": {"en": "Video"},
                              "external_ids": {"tmdb_movie": 3}}),
            ("promotions/fortnite", {"id": "promotion", "titles": {"en": "Promotion"},
                                     "external_ids": {"tmdb_episode": 4}}),
        ])
        catalog, index = build.collect(source)
        self.assertIn("sdpe01", catalog["episodes"])
        self.assertIn("theatrical-short", catalog["shorts"])
        self.assertIn("music-video", catalog["music-videos"])
        self.assertIn("promotion", catalog["promotions"])
        for external_id, dataset, ident in (("1", "episodes", "sdpe01"),
                                            ("2", "shorts", "theatrical-short"),
                                            ("3", "music-videos", "music-video"),
                                            ("4", "promotions", "promotion")):
            self.assertEqual(index["tmdb"][external_id], {"dataset": dataset, "id": ident})

        duplicate = {"id": "theatrical-short", "titles": {"en": "Another"}}
        (source / "shorts" / "disney-plus" / "theatrical-short.json").write_text(
            json.dumps(duplicate), encoding="utf-8"
        )
        with self.assertRaisesRegex(build.ValidationError, "Duplicate internal ID"):
            build.collect(source)

    def test_record_identity_and_field_shapes(self):
        base = {"id": "s01e01", "titles": {"en": "Example"}}
        invalid = [
            (base, "episodes", "s01e02.json", "id must"),
            ({"id": "s1e1", "titles": {"en": "Example"}}, "episodes", None, "aired ID"),
            ({"id": "sdpe00", "titles": {"en": "Example"}}, "episodes", None, "aired ID"),
            ({"id": "sdpe01", "titles": {"en": "Example"}, "production_codes": ["A", "B"]},
             "shorts/disney-plus", None, "production_codes"),
            ({"id": "s01e01", "titles": {}}, "episodes", None, "titles"),
            ({"id": "s01e01", "titles": {"fr_CA": "Titre"}}, "episodes", None, "language tag"),
            ({**base, "original_aspect_ratio": "0:3"}, "episodes", None, "positive ratio"),
            ({**base, "original_aspect_ratio": "1.85:0"}, "episodes", None, "positive ratio"),
            ({**base, "original_aspect_ratio": 1.5}, "episodes", None, "positive ratio"),
            ({**base, "original_air_date": "2025-05-01"}, "episodes", None, "derived"),
            ({**base, "external_ids": {}}, "episodes", None, "external_ids"),
            ({**base, "external_ids": {"tmdb_episode": "123"}}, "episodes", None, "positive integer"),
            ({**base, "external_ids": {"tmdb_episode": True}}, "episodes", None, "positive integer"),
            ({**base, "external_ids": {"tmdb_episode": 0}}, "episodes", None, "positive integer"),
            ({**base, "external_ids": {"tmdb": 123}}, "episodes", None, "unsupported external_ids"),
            ({**base, "external_ids": {"wikidata": 886}}, "episodes", None, "such as Q886"),
            ({**base, "external_ids": {"wikidata": "886"}}, "episodes", None, "such as Q886"),
            ({**base, "external_ids": {"wikidata": "https://www.wikidata.org/wiki/Q886"}},
             "episodes", None, "such as Q886"),
            ({**base, "external_ids": {"imdb": 348034}}, "episodes", None, "such as tt"),
            ({**base, "external_ids": {"imdb": "https://www.imdb.com/title/tt0348034/"}},
             "episodes", None, "such as tt"),
            ({**base, "imdb": "tt0348034"}, "episodes", None, "move imdb"),
            ({**base, "tvdb": "123"}, "episodes", None, "move tvdb"),
            ({"id": "SYN-1", "titles": {"en": "Short"}}, "shorts/tracey-ullman", None,
             "production_code"),
            ({"id": "movie-2030", "titles": {"en": "Film"},
              "planned_release_date": "2030-02-01"},
             "movies", None, "use releases"),
            ({"id": "movie-2030", "titles": {"en": "Film"},
              "planned_releases": [{"language": "en", "date": "2030-02-01", "country": "US"}]},
             "movies", None, "use releases"),
        ]
        for record, dataset, filename, message in invalid:
            with self.subTest(record=record, dataset=dataset):
                with self.assertRaisesRegex(build.ValidationError, message):
                    self.parse(record, dataset, filename)
        with self.assertRaisesRegex(build.ValidationError, "Duplicate JSON key"):
            self.parse(base, raw='{"id":"s01e01","id":"s01e01","titles":{"en":"A"}}')
        self.assertEqual(
            self.parse({**base, "original_aspect_ratio": "1.85:1"})["original_aspect_ratio"],
            "1.85:1",
        )

    def test_release_link_and_streaming_validation(self):
        base = {"id": "s01e01", "titles": {"en": "Example"}}
        invalid = [
            ({**base, "releases": [{"language": "en", "date": "2025-02-30"}]}, "date"),
            ({**base, "releases": [{"language": "fr_CA"}]}, "language"),
            ({**base, "releases": [{"language": "en", "network_episode_number": True}]},
             "network_episode_number"),
            ({**base, "releases": [{"language": "en", "unknown": 1}]}, "unsupported"),
            ({**base, "links": {"wikipedia": "http://example.org"}}, "HTTPS"),
            ({**base, "links": {"news_article": "https://example.org"}}, "invalid link name"),
            ({**base, "links": {"wikidata": "https://www.wikidata.org/wiki/Q886"}}, "invalid link name"),
            ({**base, "streaming": {"disney_plus": {
                "content_id": "abc", "url": "https://www.disneyplus.com/play/xyz"}}},
             "disagree"),
            ({**base, "streaming": {"disney_plus": {
                "audio_languages": ["en", "en"]}}}, "unique"),
            ({**base, "streaming": {"disney_plus": {"descriptions": {"en": "Copy"}}}},
             "unsupported"),
        ]
        for record, message in invalid:
            with self.subTest(record=record):
                with self.assertRaisesRegex(build.ValidationError, message):
                    self.parse(record)

        exclusive = {"id": "sdpe01", "titles": {"en": "Exclusive"},
                     "streaming": {"disney_plus": {"season": "Specials", "episode": 1}}}
        self.assertEqual(self.parse(exclusive), exclusive)
        for season in ("", 1, None):
            with self.subTest(season=season):
                exclusive["streaming"]["disney_plus"]["season"] = season
                with self.assertRaisesRegex(build.ValidationError, "season"):
                    self.parse(exclusive)

    def test_structured_sources_and_future_releases(self):
        film = {"id": "movie-2030", "titles": {"en": "Example"},
                "releases": [{"language": "en", "date": "2030-01-02", "country": "US"}]}
        online = {"publisher": "Example Press", "title": "Example announced",
                  "type": "press_release", "url": "https://example.org/announcement",
                  "published_at": "2029", "accessed_at": "2029-12-01",
                  "supports": ["English title", "Announced US theatrical release date"]}
        physical = {"publisher": "Example Archive", "title": "Film ledger",
                    "type": "archival_record", "locator": "Collection 5, box 2, page 8",
                    "published_at": "2029-11"}
        self.assertEqual(self.parse({**film, "sources": [online, physical]}, "movies")["sources"],
                         [online, physical])
        archived_physical = {**physical, "archive_url": "https://archive.example.org/ledger",
                             "accessed_at": "2029-12-01"}
        self.assertEqual(self.parse({**film, "sources": [archived_physical]}, "movies")["sources"],
                         [archived_physical])
        bad = [
            ({**online, "accessed_at": "2029-12"}, "accessed_at"),
            ({**online, "published_at": "2029-13"}, "published_at"),
            ({**online, "type": "primary"}, "type"),
            ({**online, "url": "http://example.org"}, "HTTPS"),
            ({key: value for key, value in online.items() if key != "accessed_at"}, "accessed_at"),
            ({**online, "supports": "English title"}, "supports"),
            ({**online, "supports": [""]}, "supports"),
            ({**online, "supports": ["  "]}, "supports"),
            ({**online, "supports": [42]}, "supports"),
            ({**physical, "locator": ""}, "locator"),
            ({key: value for key, value in archived_physical.items() if key != "accessed_at"},
             "accessed_at"),
            ({key: value for key, value in physical.items() if key != "locator"}, "physical locator"),
        ]
        for source, message in bad:
            with self.subTest(source=source):
                with self.assertRaisesRegex(build.ValidationError, message):
                    self.parse({**film, "sources": [source]}, "movies")
        with self.assertRaisesRegex(build.ValidationError, "duplicate release"):
            self.parse({**film, "releases": film["releases"] * 2}, "movies")

        future = (date.today() + timedelta(days=30)).isoformat()
        past = (date.today() - timedelta(days=30)).isoformat()
        announced = {"language": "en", "date": future, "country": "US"}
        with self.assertRaisesRegex(build.ValidationError, "future movie release_date belongs in releases"):
            self.parse({"id": "movie-2030", "titles": {"en": "Example"},
                        "release_date": future}, "movies")
        with self.assertRaisesRegex(build.ValidationError, "unsupported fields"):
            self.parse({"id": "s01e01", "titles": {"en": "Example"},
                        "releases": [{**announced, "status": "scheduled"}]})
        episode = {"id": "s01e01", "titles": {"en": "Example"}, "releases": [announced]}
        upcoming = self.parse(episode, as_of=date.fromisoformat(future) - timedelta(days=1))
        self.assertNotIn("original_air_date", upcoming)
        after_date = self.parse(episode, as_of=date.fromisoformat(future) + timedelta(days=1))
        self.assertEqual(after_date["original_air_date"], future)
        mixed = self.parse({"id": "s01e01", "titles": {"en": "Example"},
                            "releases": [announced, {"language": "en", "date": past,
                                                    "country": "CA"}]})
        self.assertEqual(mixed["original_air_date"], past)

    def test_source_directory_rejects_missing_or_unexpected_files(self):
        source = self.source([])
        (source / "episodes" / "notes.txt").write_text("not data", encoding="utf-8")
        with self.assertRaisesRegex(build.ValidationError, "Unexpected file"):
            build.collect(source)
        (source / "episodes" / "notes.txt").unlink()
        (source / "episodes").rmdir()
        with self.assertRaisesRegex(build.ValidationError, "Missing dataset directory"):
            build.collect(source)
