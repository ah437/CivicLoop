"""Offline tests. All rows below are invented for testing."""
import io
import json
import pathlib
import tempfile
import unittest
import zipfile

from civicloop.opendata import toronto_clean as clean
from civicloop.opendata import toronto_snapshot as snapshot

HEAD = ("Creation Date,Status,First 3 Chars of Postal Code,Intersection Street 1,"
        "Intersection Street 2,Ward,Service Request Type,Division,Section\r\n")
ROWS = [
    "2026-01-02 08:00:00.0000000,Completed,M4G,,,Don Valley West (15),Road Pothole,Transportation Services,Road Operations",
    "2026-01-02 09:00:00.0000000,New,Intersection,Queen St E,Leslie St,Toronto-Danforth (14),CaféTO,Environment, Climate & Forestry,Forestry Operations",
    "2026-01-02 10:00:00.0000000,Unknown,M5V,,,Unknown,Test Type,Unknown,Unit A, B",
    "2026-01-02 11:00:00.0000000,New,M5V,C N R , C P R,Spadina-Fort York (10),Test Type,311,Desk",
    "broken,row",
]


def make_zip():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("SR2026.csv", (HEAD + "\r\n".join(ROWS) + "\r\n").encode("cp1252"))
    return buf.getvalue()


class Clean(unittest.TestCase):
    def setUp(self):
        text = (HEAD + "\r\n".join(ROWS)).encode("cp1252").decode("cp1252")
        self.rows = [r for r, _ in clean.clean_rows(text, "2026-02-12")]

    def test_rejoins_split_division(self):
        self.assertEqual(self.rows[1][10], "Environment, Climate & Forestry")
        self.assertEqual(self.rows[1][11], "Forestry Operations")

    def test_rejoins_split_section(self):
        self.assertEqual(self.rows[2][11], "Unit A, B")

    def test_leaves_valid_nine_field_row_alone(self):
        self.assertEqual(self.rows[3][10:], ["311", "Desk"])

    def test_placeholders_become_blank(self):
        self.assertEqual(self.rows[1][4], "")
        self.assertEqual((self.rows[2][7], self.rows[2][10]), ("", ""))

    def test_ward_split_and_accents(self):
        self.assertEqual(self.rows[0][7:9], ["Don Valley West", 15])
        self.assertEqual(self.rows[1][9], "CaféTO")

    def test_unrepairable_row_is_rejected_not_hidden(self):
        self.assertIsNone(self.rows[4])

    def test_changed_columns_stop_the_run(self):
        swapped = HEAD.replace("Creation Date,Status", "Status,Creation Date")
        with self.assertRaises(ValueError):
            list(clean.clean_rows(swapped + ROWS[0], "2026-02-12"))


class Snapshot(unittest.TestCase):
    def test_error_page_is_not_saved(self):
        with self.assertRaises(ValueError):
            snapshot.check_zip(b"<html>Service unavailable</html>")

    def test_cut_off_download_is_retried(self):
        import http.client
        from unittest import mock
        good = mock.MagicMock()
        good.__enter__.return_value.read.side_effect = [http.client.IncompleteRead(b"x"), b"ok"]
        with mock.patch("urllib.request.urlopen", return_value=good), mock.patch("time.sleep"):
            self.assertEqual(snapshot.get("http://example.test"), b"ok")

    def test_too_many_rejected_rows_stop_the_run(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            (d / "sr2026_2026-02-12.zip").write_bytes(make_zip())
            with self.assertRaises(ValueError):
                clean.run(d / "sr2026_2026-02-12.zip", d / "c.csv")

    def test_saves_once_then_skips_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            (d / "sr2026.zip").write_bytes(make_zip())
            api = {"result": {"resources": [
                {"name": "311 Service Requests 2026", "format": "ZIP", "url": (d / "sr2026.zip").as_uri()},
                {"name": "readme", "format": "XLSX", "url": "unused"}]}}
            (d / "api.json").write_text(json.dumps(api))
            args = {"years": {2026}, "out": d / "out", "api": (d / "api.json").as_uri()}
            self.assertEqual(snapshot.run(today="2026-02-12", **args), ["sr2026_2026-02-12.zip"])
            self.assertEqual(snapshot.run(today="2026-03-12", **args), [])
            good, bad = clean.run(d / "out" / "sr2026_2026-02-12.zip", d / "c.csv", max_rejected=0.5)
            self.assertEqual((good, bad), (4, 1))


if __name__ == "__main__":
    unittest.main()
