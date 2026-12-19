from copy import deepcopy
import unittest
from device_review import REQUIRED_DEVICES, REQUIRED_CHECKS, device_refusals

class Acceptance(unittest.TestCase):
    def setUp(self):
        self.master='0'*64
        self.media={'frames':200}
        self.rows=[dict(device=d,master_sha256=self.master,reviewed_frames=200,verdict='PASS',
                         reviewer='Video Reviewer',player='Playback app',display='Display setup',
                         audio_route='Headphones',reviewed_at='2026-12-19T07:40:00Z',
                         checks={name:True for name in REQUIRED_CHECKS}) for d in sorted(REQUIRED_DEVICES)]
    def check(self,rows,key='INDEPENDENT_REVIEWER'):
        return device_refusals(self.master,self.media,rows,approval_verified=lambda row:key)
    def test_all_devices_clear(self):
        self.assertEqual(self.check(self.rows),[])
    def test_incomplete_device_and_scope_fail(self):
        self.rows.pop()
        self.rows[0]['reviewed_frames']=80
        self.assertTrue(any('exact complete' in x for x in self.check(self.rows)))
        self.assertTrue(any('is missing' in x for x in self.check(self.rows)))
    def test_owner_hold_and_unverified_review_fail(self):
        self.rows[0]['verdict']='HOLD'
        self.assertTrue(any('on hold' in x for x in self.check(self.rows,key='OWNER')))
        self.assertTrue(any('Independent' in x for x in self.check(self.rows,key='OWNER')))
        self.assertTrue(any('no verified' in x for x in self.check(self.rows,key=None)))
    def test_nonmatching_sha_and_duplicate_fail(self):
        self.rows.append(deepcopy(self.rows[0]))
        self.rows[0]['master_sha256']='1'*64
        self.assertTrue(any('exact complete' in x for x in self.check(self.rows)))
        self.assertTrue(any('duplicated' in x for x in self.check(self.rows)))

if __name__=='__main__':
    unittest.main()
