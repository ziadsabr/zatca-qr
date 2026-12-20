import base64
import unittest
from datetime import datetime, timezone

from zatca_qr import ZatcaQRError, decode, encode

# Sample from memory of ZATCA's published example; confirm against official docs.
SAMPLE = "AQxCb2JzIFJlY29yZHMCDzMxMDEyMjM5MzUwMDAwMwMUMjAyMi0wNC0yNVQxNTozMDowMFoEBzEwMDAuMDAFBjE1MC4wMA=="


class ZatcaQRTests(unittest.TestCase):
    def test_known_sample(self):
        got = encode("Bobs Records", "310122393500003", "2022-04-25T15:30:00Z", "1000.00", "150.00")
        self.assertEqual(got, SAMPLE)

    def test_roundtrip_arabic_name(self):
        payload = encode("شركة الأفق للتجارة", "300000000000003", "2026-12-20T10:00:00Z", 115, 15)
        data = decode(payload)
        self.assertEqual(data["seller_name"], "شركة الأفق للتجارة")
        self.assertEqual(data["total"], "115.00")
        self.assertEqual(data["vat_total"], "15.00")

    def test_datetime_utc(self):
        dt = datetime(2026, 12, 20, 10, 0, 0, tzinfo=timezone.utc)
        data = decode(encode("Shop", "300000000000003", dt, "10", "1.5"))
        self.assertEqual(data["timestamp"], "2026-12-20T10:00:00Z")

    def test_bad_vat_number(self):
        with self.assertRaises(ZatcaQRError):
            encode("Shop", "123", "2026-12-20T10:00:00Z", "10", "1")

    def test_bad_base64(self):
        with self.assertRaises(ZatcaQRError):
            decode("not base64!!")

    def test_truncated(self):
        raw = base64.b64decode(SAMPLE)[:-3]
        with self.assertRaises(ZatcaQRError):
            decode(base64.b64encode(raw).decode())

    def test_missing_fields(self):
        raw = bytes([1, 3]) + b"abc"
        with self.assertRaises(ZatcaQRError):
            decode(base64.b64encode(raw).decode())

    def test_phase2_tags_preserved(self):
        raw = base64.b64decode(SAMPLE) + bytes([6, 2]) + b"\x01\x02"
        data = decode(base64.b64encode(raw).decode())
        self.assertEqual(data["tag_6"], b"\x01\x02")


if __name__ == "__main__":
    unittest.main()
