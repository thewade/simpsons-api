import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("simpsons_build", ROOT / "scripts" / "build.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class BuildTests(unittest.TestCase):
    def test_public_api_outputs_and_checksums(self):
        from hashlib import sha256

        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "v1"
            count = module.build(ROOT / "data", out)
            catalog, indexes = module.collect(ROOT / "data")
            self.assertEqual(count, sum(map(len, catalog.values())))
            expected_files = set(module.DATASETS.values()) | {
                f"{scheme}.json" for scheme in module.SCHEMES
            }
            manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["api_version"], 1)
            self.assertEqual(set(manifest["files"]), expected_files)
            for relative, checksum in manifest["files"].items():
                payload = (out / relative).read_bytes()
                self.assertEqual(checksum, sha256(payload).hexdigest(), relative)
            for dataset, relative in module.DATASETS.items():
                self.assertEqual(json.loads((out / relative).read_text(encoding="utf-8")),
                                 catalog[dataset])
            for scheme in module.SCHEMES:
                self.assertEqual(json.loads((out / f"{scheme}.json").read_text(encoding="utf-8")),
                                 indexes[scheme])
            for scheme in module.SCHEMES:
                lookup = json.loads((out / f"{scheme}.json").read_text(encoding="utf-8"))
                for external_id, target in lookup.items():
                    record = catalog[target["dataset"]][target["id"]]
                    values = (record.get("production_codes", []) +
                              ([record["production_code"]] if "production_code" in record else [])) \
                        if scheme == "production" else [record.get(scheme)]
                    self.assertIn(external_id, values)
            spec = json.loads((out / "openapi.json").read_text(encoding="utf-8"))
            self.assertEqual(spec, module.openapi_document())
            self.assertEqual((out / "openapi.json").read_bytes(),
                             (out.parent / "openapi.json").read_bytes())
            self.assertEqual(set(spec["paths"]), {f"/v1/{name}" for name in expected_files} |
                             {"/v1/manifest.json"})
            self.assertEqual({p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()},
                             expected_files | {"manifest.json", "openapi.json"})
            self.assertEqual({p.name for p in out.parent.iterdir() if p.is_file()},
                             {"openapi.json"})
            first_manifest = (out / "manifest.json").read_bytes()
            module.build(ROOT / "data", out)
            self.assertEqual((out / "manifest.json").read_bytes(), first_manifest)

    def test_derived_dates_and_combined_production_lookups(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "v1"
            module.build(ROOT / "data", out)
            episodes = json.loads((out / "episodes.json").read_text(encoding="utf-8"))
            for ident, record in episodes.items():
                dates = [release["date"] for release in record.get("releases", [])
                         if "date" in release]
                if dates:
                    self.assertEqual(record["original_air_date"], min(dates), ident)
                else:
                    self.assertNotIn("original_air_date", record, ident)
            production = json.loads((out / "production.json").read_text(encoding="utf-8"))
            combined = json.loads((out / "disney-plus-episodes.json").read_text(encoding="utf-8"))
            for ident, record in combined.items():
                for code in record.get("production_codes", []):
                    self.assertEqual(production[code],
                                     {"dataset": "disney-plus-episodes", "id": ident})
            self.assertEqual(production["7G08"], {"dataset": "episodes", "id": "s01e01"})
            self.assertEqual(production["MG01"],
                             {"dataset": "shorts/tracey-ullman", "id": "MG01"})
            self.assertEqual(production["35ABF22"],
                             {"dataset": "disney-plus-episodes", "id": "sdpe01"})
            tvdb = json.loads((out / "tvdb.json").read_text(encoding="utf-8"))
            self.assertEqual(tvdb["4350173"],
                             {"dataset": "shorts/tracey-ullman", "id": "MG01"})

    def test_failed_validation_preserves_existing_output(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "data"
            out = Path(temp) / "v1"
            for dataset in module.DATASETS:
                (source / dataset).mkdir(parents=True)
            out.mkdir()
            (out / "sentinel").write_text("preserve", encoding="utf-8")
            (source / "episodes" / "s01e01.json").write_text(
                '{"id":"s01e01","id":"s01e01"}', encoding="utf-8")
            with self.assertRaises(module.ValidationError):
                module.build(source, out)
            self.assertEqual((out / "sentinel").read_text(encoding="utf-8"), "preserve")


class ValidationTests(unittest.TestCase):
    def test_build_tvdb_index_from_records(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "data"
            out = Path(temp) / "dist" / "v1"
            for dataset in module.DATASETS:
                (source / dataset).mkdir(parents=True)
            for dataset, ident, tvdb in (
                    ("episodes", "s01e01", "123"),
                    ("episodes", "s01e02", None),
                    ("seasons", "s01", "456"),
                    ("shorts/disney-plus", "sample-short", "789")):
                record = {"id": ident, "titles": {"en": ident}}
                if tvdb is not None:
                    record["tvdb"] = tvdb
                (source / dataset / f"{ident}.json").write_text(json.dumps(record), encoding="utf-8")
            module.build(source, out)
            self.assertEqual(json.loads((out / "tvdb.json").read_text(encoding="utf-8")), {
                "123": {"dataset": "episodes", "id": "s01e01"},
                "456": {"dataset": "seasons", "id": "s01"},
                "789": {"dataset": "shorts/disney-plus", "id": "sample-short"},
            })

    def test_rejects_duplicate_external_ids(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "data"
            for dataset in module.DATASETS:
                (source / dataset).mkdir(parents=True)
            for dataset, ident in (("episodes", "s01e01"), ("seasons", "s01")):
                (source / dataset / f"{ident}.json").write_text(json.dumps({
                    "id": ident, "titles": {"en": ident}, "tvdb": "SAME"
                }), encoding="utf-8")
            with self.assertRaisesRegex(module.ValidationError, "Duplicate tvdb"):
                module.collect(source)

    def test_rejects_missing_non_episode_production(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "MG01.json"
            path.write_text(json.dumps({"id": "MG01", "titles": {"en": "Good Night"}}))
            with self.assertRaisesRegex(module.ValidationError, "production_code"):
                module.parse_record(path, "shorts/tracey-ullman")

    def test_rejects_wrong_original_aspect_ratio(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "s20e10.json"
            record = {"id": "s20e10", "titles": {"en": "Example"},
                      "original_aspect_ratio": "4:3"}
            path.write_text(json.dumps(record), encoding="utf-8")
            with self.assertRaisesRegex(module.ValidationError, "original_aspect_ratio"):
                module.parse_record(path, "episodes")

    def test_disney_short_allows_slug_without_production_code(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sample-short.json"
            path.write_text(json.dumps({"id": "sample-short", "titles": {"en": "Sample Short"},
                                        "releases": [{"language": "en", "date": "2025-11-01"}]}),
                            encoding="utf-8")
            self.assertNotIn("production_code", module.parse_record(path, "shorts/disney-plus"))
            bad = Path(temp) / "SampleShort.json"
            bad.write_text(json.dumps({"id": "SampleShort", "titles": {"en": "Sample"}}),
                           encoding="utf-8")
            with self.assertRaisesRegex(module.ValidationError, "lowercase title slug"):
                module.parse_record(bad, "shorts/disney-plus")

    def test_special_allows_slug_without_production_code(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sample-special.json"
            path.write_text(json.dumps({"id": "sample-special", "titles": {"en": "Sample Special"}}),
                            encoding="utf-8")
            self.assertNotIn("production_code", module.parse_record(path, "specials"))
            bad = Path(temp) / "SampleSpecial.json"
            bad.write_text(json.dumps({"id": "SampleSpecial", "titles": {"en": "Sample"}}),
                           encoding="utf-8")
            with self.assertRaisesRegex(module.ValidationError, "lowercase title slug"):
                module.parse_record(bad, "specials")

    def test_rejects_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "s01e01.json"
            path.write_text('{"id":"s01e01","id":"s01e01","titles":{"en":"Hello"}}')
            with self.assertRaisesRegex(module.ValidationError, "Duplicate JSON key"):
                module.parse_record(path, "episodes")

    def test_rejects_bad_language_tag(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "s01e01.json"
            path.write_text(json.dumps({"id": "s01e01", "titles": {"fr_CA": "Titre"}}))
            with self.assertRaisesRegex(module.ValidationError, "language tag"):
                module.parse_record(path, "episodes")

    def test_releases_allow_unknown_dates_and_derive_first_air_date(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "s01e01.json"
            record = {"id": "s01e01", "titles": {"en": "Example"}, "releases": [
                {"language": "en", "date": "2009-03-22", "country": "US", "network": "FOX"},
                {"language": "en", "date": "2009-03-17", "country": "GB", "network": "Sky1"},
                {"language": "fr-CA", "country": "CA", "network": "Noovo",
                 "network_episode_number": 12},
            ]}
            path.write_text(json.dumps(record), encoding="utf-8")
            parsed = module.parse_record(path, "episodes")
            self.assertEqual(parsed["original_air_date"], "2009-03-17")
            self.assertNotIn("date", parsed["releases"][2])
            self.assertEqual(parsed["releases"][2]["network_episode_number"], 12)
            for invalid in (
                {"language": "fr-CA", "date": None},
                {"language": "fr_CA"},
                {"language": "en", "date": "2009-02-30"},
                {"language": "en", "country": "UK1"},
                {"language": "en", "network": " "},
                {"language": "fr-CA", "network_episode_number": 0},
                {"language": "fr-CA", "network_episode_number": True},
                {"language": "fr-CA", "network_episode_number": 1.5},
            ):
                with self.subTest(invalid=invalid):
                    record["releases"] = [invalid]
                    path.write_text(json.dumps(record), encoding="utf-8")
                    with self.assertRaises(module.ValidationError):
                        module.parse_record(path, "episodes")
            record["releases"] = [{"language": "en", "date": "2009-03-17"}]
            record["original_air_date"] = "2009-03-22"
            path.write_text(json.dumps(record), encoding="utf-8")
            with self.assertRaisesRegex(module.ValidationError, "derived from releases"):
                module.parse_record(path, "episodes")

    def test_validates_reference_links(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "s01e01.json"
            record = {"id": "s01e01", "titles": {"en": "Example"},
                      "links": {"wikipedia": "https://en.wikipedia.org/wiki/List_of_The_Simpsons_episodes#ep1"}}
            path.write_text(json.dumps(record))
            self.assertEqual(module.parse_record(path, "episodes")["links"], record["links"])
            record["links"] = {"wikipedia": None}
            path.write_text(json.dumps(record))
            self.assertIsNone(module.parse_record(path, "episodes")["links"]["wikipedia"])
            for invalid in (None, {}, {"wikipedia": "http://en.wikipedia.org/wiki/Example"},
                            {"bad name": "https://example.org"},
                            {"wikipedia": "https://user@example.org/page"},
                            {"wikipedia": False}):
                with self.subTest(links=invalid):
                    record["links"] = invalid
                    path.write_text(json.dumps(record))
                    with self.assertRaisesRegex(module.ValidationError, "links|link name"):
                        module.parse_record(path, "episodes")
            record["tvdb"] = "55452"
            record["links"] = {"tvdb": "https://thetvdb.com/series/the-simpsons/episodes/55452"}
            path.write_text(json.dumps(record))
            with self.assertRaisesRegex(module.ValidationError, "redundant"):
                module.parse_record(path, "episodes")

    def test_rejects_affiliate_amazon_listing(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "s14.json"
            path.write_text(json.dumps({
                "id": "s14", "titles": {"en": "Season Fourteen"},
                "amazon_listings": [{"url": "https://www.amazon.ca/dp/B005SOH7QS?tag=affiliate",
                                     "asin": "B005SOH7QS", "format": "dvd"}]
            }))
            with self.assertRaisesRegex(module.ValidationError, "clean HTTPS ASIN link"):
                module.parse_record(path, "seasons")

    def test_movie_without_production_code_and_release_date_validation(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "movie-2027.json"
            record = {"id": "movie-2027", "titles": {"en": "New Movie"},
                      "planned_release_date": "2027-09-03"}
            path.write_text(json.dumps(record))
            self.assertEqual(module.parse_record(path, "movies"), record)
            record["planned_release_date"] = "2027-02-30"
            path.write_text(json.dumps(record))
            with self.assertRaisesRegex(module.ValidationError, "planned_release_date"):
                module.parse_record(path, "movies")
            path = Path(temp) / "new-movie.json"
            record["id"] = "new-movie"
            record["planned_release_date"] = "2027-09-03"
            path.write_text(json.dumps(record))
            with self.assertRaisesRegex(module.ValidationError, "movie-YYYY"):
                module.parse_record(path, "movies")

class StreamingTests(unittest.TestCase):
    def _parse(self, disney, dataset='episodes', ident='s01e01'):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / f'{ident}.json'
            path.write_text(json.dumps({'id':ident, 'titles':{'en':'Example'},'streaming':{'disney_plus': disney}}))
            return module.parse_record(path,dataset)

    def test_accepts_verified_shape(self):
        record = self._parse({'content_id':'abc-123','url':'https://www.disneyplus.com/play/abc-123'})
        self.assertEqual(record['streaming']['disney_plus']['content_id'], 'abc-123')

    def test_rejects_mismatched_content_id(self):
        with self.assertRaisesRegex(module.ValidationError, 'disagree'):
            self._parse({'content_id':'abc','url':'https://www.disneyplus.com/play/xyz'})

    def test_rejects_unsupported_playback_parameters(self):
        with self.assertRaisesRegex(module.ValidationError, 'no query/fragment'):
            self._parse({'url':'https://www.disneyplus.com/play/abc?t=30'})

    def test_rejects_unsupported_language_overrides(self):
        with self.assertRaisesRegex(module.ValidationError, 'unsupported Disney'):
            self._parse({'content_id':'abc','audio_language':'fr-CA'})

    def test_accepts_observed_catalog_fields(self):
        disney = {'content_id': 'abc', 'season': 9, 'episode': 3,
                  'titles': {'en-US': "Lisa's Sax"},
                  'audio_languages': ['en-US', 'fr-CA'],
                  'subtitle_languages': [], 'observed_at': '2026-12-06'}
        self.assertEqual(self._parse(disney)['streaming']['disney_plus'], disney)

    def test_rejects_bad_observation(self):
        for field, value in [('season', True), ('episode', 0),
                             ('titles', {'fr_ca': 'Titre'}),
                             ('audio_languages', ['en-US', 'en-US']),
                             ('subtitle_languages', ['fr_ca']),
                             ('observed_at', '2026-02-30')]:
            with self.subTest(field=field), self.assertRaises(module.ValidationError):
                self._parse({'content_id': 'abc', field: value})

    def test_rejects_provider_descriptions(self):
        with self.assertRaisesRegex(module.ValidationError, 'unsupported Disney'):
            self._parse({'content_id': 'abc', 'descriptions': {'en': 'Copy'}})

    def test_nonseason_items_accept_observations_without_episode_numbers(self):
        disney = {'content_id': 'abc', 'titles': {'en': 'Provider title'},
                  'audio_languages': ['en'], 'subtitle_languages': ['fr-CA'],
                  'observed_at': '2026-12-06'}
        for dataset, ident in [('shorts/disney-plus', 'sample-short'),
                               ('movies', 'movie-2007')]:
            with self.subTest(dataset=dataset):
                self.assertEqual(self._parse(disney, dataset, ident)['streaming']['disney_plus'], disney)
                with self.assertRaisesRegex(module.ValidationError, 'season'):
                    self._parse({**disney, 'season': 1}, dataset, ident)

    def test_exclusive_uses_named_disney_season_and_order(self):
        disney = {'content_id': 'abc', 'season': 'Exclusives', 'episode': 2,
                  'observed_at': '2026-12-06'}
        self.assertEqual(self._parse(disney, 'disney-plus-episodes', 'sdpe02')
                         ['streaming']['disney_plus'], disney)
        for changed in ({**disney, 'season': 99}, {**disney, 'episode': 0},
                        {key: value for key, value in disney.items() if key != 'season'},
                        {key: value for key, value in disney.items() if key != 'episode'}):
            with self.subTest(changed=changed), self.assertRaises(module.ValidationError):
                self._parse(changed, 'disney-plus-episodes', 'sdpe02')
