import unittest

from ghl_common.tokens import Cipher, ConfigError, TokenError


class Tokens(unittest.TestCase):
    def test_round_trip_and_owner_binding(self):
        c = Cipher("key-1")
        blob = c.seal("locA", "secret-token")
        self.assertEqual(c.open("locA", blob), "secret-token")
        with self.assertRaises(TokenError) as e:
            c.open("locB", blob)
        self.assertEqual(str(e.exception), "wrong_owner")

    def test_wrong_key_and_garbage_are_undecryptable(self):
        blob = Cipher("key-1").seal("locA", "t")
        for key, data in (("key-2", blob), ("key-1", "not-a-token")):
            with self.assertRaises(TokenError) as e:
                Cipher(key).open("locA", data)
            self.assertEqual(str(e.exception), "undecryptable")

    def test_config_errors_are_a_different_type(self):
        with self.assertRaises(ConfigError):
            Cipher("")
        self.assertFalse(issubclass(ConfigError, TokenError) or issubclass(TokenError, ConfigError))

    def test_missing_cryptography_is_a_config_error(self):
        import sys
        saved = {k: sys.modules.get(k) for k in ("cryptography", "cryptography.fernet")}
        sys.modules["cryptography.fernet"] = None
        try:
            with self.assertRaises(ConfigError) as e:
                Cipher("key")
            self.assertEqual(str(e.exception), "cryptography_missing")
        finally:
            for k, v in saved.items():
                if v is None:
                    sys.modules.pop(k, None)
                else:
                    sys.modules[k] = v

    def test_info_separates_keys(self):
        blob = Cipher("k", info=b"a").seal("o", "v")
        with self.assertRaises(TokenError):
            Cipher("k", info=b"b").open("o", blob)
