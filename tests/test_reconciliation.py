"""Reconciliation checks on the committed aggregate tables.

The raw BTS archives are not in the repository, so these tests check the
committed CSVs against each other and against the balance rules stated in the
README. Standard library only: run with `python -m unittest discover -v`.
"""
import csv
import unittest
from collections import defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
COUNTS = ["flights", "cancelled", "diverted", "arrivals_measured",
          "on_time_arrivals", "late_arrivals", "arrival_status_missing"]
TOTAL_FLIGHTS = 1_158_590  # stated in README.md and RESULTS.md


def rows(name):
    with open(DATA / name, newline="", encoding="utf-8") as f:
        out = list(csv.DictReader(f))
    for r in out:
        for k in COUNTS:
            r[k] = int(r[k])
    return out


class CarrierMonth(unittest.TestCase):
    def setUp(self):
        self.cm = rows("carrier_month_combined.csv")

    def test_twenty_unique_carrier_months(self):
        keys = {(r["month"], r["marketing_carrier"]) for r in self.cm}
        self.assertEqual(len(self.cm), 20)
        self.assertEqual(len(keys), 20)

    def test_every_flight_is_accounted_for(self):
        for r in self.cm:
            self.assertEqual(
                r["flights"],
                r["cancelled"] + r["diverted"] + r["arrivals_measured"] + r["arrival_status_missing"],
                (r["month"], r["marketing_carrier"]))
            self.assertEqual(r["arrivals_measured"], r["on_time_arrivals"] + r["late_arrivals"])

    def test_on_time_rate_is_on_time_over_measured(self):
        for r in self.cm:
            self.assertAlmostEqual(float(r["on_time_rate_completed"]),
                                   r["on_time_arrivals"] / r["arrivals_measured"], places=5)

    def test_total_matches_the_published_figure(self):
        self.assertEqual(sum(r["flights"] for r in self.cm), TOTAL_FLIGHTS)

    def test_combined_file_is_the_two_monthly_files(self):
        monthly = rows("carrier_month_2025_01.csv") + rows("carrier_month_2025_02.csv")
        key = lambda r: (r["month"], r["marketing_carrier"])
        self.assertEqual({key(r): r["flights"] for r in monthly},
                         {key(r): r["flights"] for r in self.cm})


class RouteMonth(unittest.TestCase):
    def test_routes_reconcile_to_carrier_months(self):
        totals = defaultdict(lambda: defaultdict(int))
        for r in rows("route_month_combined.csv"):
            for k in COUNTS:
                totals[(r["month"], r["marketing_carrier"])][k] += r[k]
        for r in rows("carrier_month_combined.csv"):
            got = totals[(r["month"], r["marketing_carrier"])]
            for k in COUNTS:
                self.assertEqual(got[k], r[k], (r["month"], r["marketing_carrier"], k))


if __name__ == "__main__":
    unittest.main()
