import unittest

from luma.update_security import verify_ed25519


class Ed25519VerificationTests(unittest.TestCase):
    def test_rfc8032_empty_message_vector(self):
        public_key = bytes.fromhex(
            "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
        )
        signature = bytes.fromhex(
            "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
            "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"
        )
        self.assertTrue(verify_ed25519(public_key, b"", signature))

    def test_tampered_message_is_rejected(self):
        public_key = bytes.fromhex(
            "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
        )
        signature = bytes.fromhex(
            "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
            "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"
        )
        self.assertFalse(verify_ed25519(public_key, b"tampered", signature))

    def test_malformed_key_and_signature_are_rejected(self):
        self.assertFalse(verify_ed25519(b"short", b"message", b"signature"))


if __name__ == "__main__":
    unittest.main()
