import isolation
from dataclasses import asdict
import json
from pathlib import Path
import tempfile
import unittest
from mosi_data.database import Database
from mosi_control.profiles import Profile, ProfileStore, NAMES
from mosi_app import identity, data_path


class Profiles34(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=isolation.HOME)
        self.addCleanup(self.tmp.cleanup)
        self.db = Database(Path(self.tmp.name) / "profiles.db")
        self.addCleanup(self.db.close)
        self.store = ProfileStore(self.db)

    def test_default_generic_crud_duplicate_archive_import_export(self):
        self.assertEqual(len(self.store.list()), 10)
        profile = self.store.save(Profile(name="Test-only", instructions="Synthetic text"))
        self.assertEqual(self.store.get(profile.id).instructions, "Synthetic text")
        profile.objective = "Updated"
        self.store.save(profile)
        copy = self.store.duplicate(profile.id)
        self.assertNotEqual(copy.id, profile.id)
        self.store.archive(profile.id)
        self.assertNotIn(profile.id, [p.id for p in self.store.list()])
        imported = self.store.import_json(json.dumps(asdict(copy)))
        self.assertNotEqual(imported.id, copy.id)
        self.store.reset_defaults()
        self.assertTrue(all(any(p.name == n for p in self.store.list()) for n in NAMES))

    def test_profile_cannot_grant_tools_auto_or_unknown_permissions(self):
        for raw in ({"name": "Invalid", "tools": "shell"}, {"name": "Invalid", "modality": "auto"},
                    {"name": "Invalid", "permissions": {"allow": "*"}}):
            with self.assertRaises((ValueError, TypeError)):
                self.store.import_json(json.dumps(raw))

    def test_editions_separate_storage_and_settings_without_vault_migration(self):
        env = {"HOME": str(isolation.HOME), "XDG_DATA_HOME": str(isolation.HOME / "data"),
               "LOCALAPPDATA": str(isolation.HOME / "windows-data")}
        personal, public = identity("personal"), identity("public")
        self.assertEqual(personal.data_slug, "mosi-public")
        self.assertNotEqual(personal.settings_app, public.settings_app)
        for platform in ("posix", "nt"):
            self.assertNotEqual(data_path(personal, env, platform), data_path(public, env, platform))
            self.assertTrue(data_path(public, env, platform).is_relative_to(isolation.HOME))
