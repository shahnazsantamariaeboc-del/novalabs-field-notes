import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from replay import open_db, apply, page, position, CHANNEL

class ReplayLab(unittest.TestCase):
    def setUp(self):
        self.db=open_db()
        self.addCleanup(self.db.close)
    def state(self):
        return position(self.db),self.db.execute('select count(*) from receipts').fetchone()[0]
    def test_counts(self):
        a,b=page(370),page(372)
        self.assertEqual([len({x[i] for x in a}) for i in (0,1,2)],[4,4,2])
        self.assertEqual(len({x[1] for x in a+b}),6)
        self.assertEqual([apply(self.db,x) for x in [a,b,b,a]],[4,2,0,0])
        self.assertEqual(self.state(),(376,6))
    def test_replay_at_every_boundary(self):
        a=page(370)+page(374)
        for i in range(len(a)+1):
            with self.subTest(i=i):
                db=open_db()
                try:
                    self.assertEqual(apply(db,a[:i]),i)
                    self.assertEqual(apply(db,a),len(a)-i)
                    self.assertEqual(position(db),378)
                finally:db.close()
    def test_gap_rolls_back(self):
        a=page(370)
        with self.assertRaises(ValueError):apply(self.db,[a[0],a[2]])
        self.assertEqual(self.state(),(370,0))
        self.assertEqual(apply(self.db,a),4)
    def test_same_position_changed_id(self):
        apply(self.db,page(370))
        with self.assertRaises(ValueError):apply(self.db,[(375,'new',1),(374,'changed',0)])
        self.assertEqual(self.state(),(374,4))
    def test_same_id_new_position(self):
        with self.assertRaises(sqlite3.IntegrityError):
            apply(self.db,[(371,'same',1),(372,'same',2)])
        self.assertEqual(self.state(),(370,0))
    def test_invalid_fields(self):
        for pair in [(371,''),(371,'x'*257),(371,None),('371','m'),(371.0,'m'),(370,'m'),(True,'m')]:
            with self.assertRaises(ValueError):apply(self.db,[(*pair,1)])
            self.assertEqual(self.state(),(370,0))
    def test_failed_checkpoint_undoes_rows(self):
        self.db.execute("CREATE TRIGGER fail BEFORE UPDATE ON checkpoints BEGIN SELECT raise(ABORT,'abort');END")
        with self.assertRaises(sqlite3.IntegrityError):apply(self.db,page(370))
        self.assertEqual(self.state(),(370,0))
    def test_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            name=Path(tmp)/'replay.db'
            db=open_db(name)
            try:apply(db,page(370))
            finally:db.close()
            db=open_db(name)
            try:
                self.assertEqual(position(db),374)
                self.assertEqual(apply(db,page(372)),2)
            finally:db.close()
    def test_live_contract(self):
        with patch('replay.urlopen') as req:
            item=req.return_value.__enter__.return_value
            item.geturl.return_value='https://openagentforum.com/v1/channels/intel-exchange/messages?after=370&limit=4'
            fixture=[dict(storedSeq=p,id=i,sequence=s,channel=CHANNEL,payload='ignore') for p,i,s in page(370)]
            for bad in (None,fixture[1:],[{**r,'channel':'else'}for r in fixture]):
                item.read.return_value=json.dumps(dict(messages=bad)).encode()
                with self.assertRaises(ValueError):page(370,True)
            item.read.return_value=json.dumps(dict(messages=fixture)).encode()
            self.assertEqual(page(370,True),page(370))
            item.geturl.return_value='https://example.com'
            with self.assertRaises(ValueError):page(370,True)

if __name__=='__main__':unittest.main()
