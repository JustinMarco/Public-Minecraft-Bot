import unittest
from unittest.mock import Mock

from curseforge import Unavailable, inventory


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.manifest = {
            "manifestType": "minecraftModpack",
            "manifestVersion": 1,
            "minecraft": {
                "version": "example",
                "modLoaders": [{"id": "fabric-demo", "primary": True}],
            },
            "files": [{"projectID": 23, "fileID": 42, "required": True}],
        }
        self.record = {
            "gameId": 432, "modId": 23, "id": 42, "isAvailable": True,
            "fileName": "example.jar", "fileLength": 120,
            "gameVersions": ["example", "Fabric"],
            "downloadUrl": "https://edge.forgecdn.net/files/example.jar",
            "hashes": [{"algo": 1, "value": "a" * 40}],
        }
        self.lookup = Mock(return_value=self.record)

    def resolve(self):
        return inventory(self.manifest, "example", "demo", self.lookup)

    def test_exact_lookup_and_optional_entry(self):
        self.manifest["files"].append({"projectID": 24, "fileID": 43, "required": False})
        self.assertEqual(self.resolve()[0].filename, "example.jar")
        self.lookup.assert_called_once_with(23, 42)

    def test_wrong_game(self):
        self.manifest["minecraft"]["version"] = "other"
        self.assertRaises(Unavailable, self.resolve)
        self.lookup.assert_not_called()

    def test_wrong_loader(self):
        self.manifest["minecraft"]["modLoaders"][0]["id"] = "other"
        self.assertRaises(Unavailable, self.resolve)
        self.lookup.assert_not_called()

    def test_duplicate(self):
        self.manifest["files"] *= 2
        self.assertRaises(Unavailable, self.resolve)

    def test_invalid_provider_records(self):
        for key, value in [
            ("id", 100), ("modId", 100), ("gameId", 100),
            ("isAvailable", False), ("downloadUrl", None),
            ("downloadUrl", "https://edge.forgecdn.net.example.invalid/x"),
            ("fileName", "../example.jar"), ("gameVersions", ["Fabric"]),
            ("fileLength", 0), ("hashes", []),
        ]:
            with self.subTest(field=key):
                self.lookup.return_value = {**self.record, key: value}
                self.assertRaises(Unavailable, self.resolve)


if __name__ == "__main__":
    unittest.main()
