"""Regression traps for cross-episode and material-to-event transfers."""
import json
import unittest

import tyre_control as review


class TyreControls(unittest.TestCase):
    def test_replay_the_pinned_editions(self):
        actual = review.extract()
        self.assertEqual(actual, json.loads(review.OUT.read_text()))
        h = actual["hebrew"]
        self.assertEqual(h["sameClosingWords"], ["Ezek.27.36", "Ezek.28.19"])
        hits = h["spellingOrLemma"]
        self.assertEqual(len(hits), 14)
        self.assertEqual([x for x, _, num in hits if num == "8658"], ["Ezek.1.16", "Ezek.10.9", "Ezek.28.13"])
        self.assertEqual([x for x, _, num in hits if num == "8659" and x.startswith("Ezek.")],
                         ["Ezek.27.12", "Ezek.27.25", "Ezek.38.13"])

    def test_do_not_transfer_the_campaign_or_the_verb(self):
        t, s = [review.flat((review.CACHE / f"{n}.html").read_text()) for n in ("treaty", "siege")]
        for old, new in [("third campaign", "eighth campaign"), ("Ša-pī-Bēl", "Tyre"),
                         ("I opened ( all of ) his routes", "I dissolved it with water")]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                review.episodes(t, s.replace(old, new))
        with self.assertRaises(ValueError):
            review.episodes(t.replace("your ships", "your city"), s)

    def test_overlapping_age_labels_do_not_date_loss(self):
        data = json.loads(review.INPUT.read_text())["tyreCore"]
        result = review.sediments(data)
        self.assertIsNone(result["cityLossDate"])
        self.assertEqual(result["commonEnvelopeCalBCE"], [740, 410])
        for mutation in ({"eventAttribution": "sixth century"}, {"unit": "C"}, {"id": "TIX"}):
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                review.sediments(dict(data, **mutation))


if __name__ == "__main__":
    unittest.main()
