import unittest

from agreement_score import groups,top,iou,validate


def window(left, right):
    return [[left,0,right,10],"visible","alternative","prediction"]


class AgreementTests(unittest.TestCase):
    def test_chain_is_not_consensus(self):
        rows={f"{i}.1":window(i*5,i*5+10) for i in [1,2,3]}
        self.assertEqual(top(groups(rows)),2)
        self.assertEqual(top(groups(rows,.35)),1)
        self.assertEqual(top(groups(rows,near=True)),3)

    def test_single_reader_cannot_vote_twice(self):
        rows={k:window(0,10) for k in ("1.1","1.2","2.1","3.2")}
        self.assertEqual(top(groups(rows)),3)
        self.assertEqual(top(groups(rows,first=True)),2)
        self.assertEqual(groups(rows)[0]["ids"],("1.1","2.1","3.2"))

    def test_edge(self):
        self.assertEqual(iou([0,0,6,6],[4,0,10,6]),.20)
        self.assertEqual(top(groups({"1.1":window(0,6),"2.1":window(4,10)})),2)
        self.assertEqual(top(groups({})),0)

    def test_invalid_frame(self):
        data={f"{i:02}":[] for i in range(1,11)}
        validate(data)
        data["01"]=[window(10,530)]
        with self.assertRaises(ValueError):
            validate(data)
        del data["01"]
        with self.assertRaises(ValueError):
            validate(data)


if __name__=="__main__":
    unittest.main()
