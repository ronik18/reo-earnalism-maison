from copy import deepcopy
import unittest

from screening_kit import PROFILES, QUESTIONS, make_packet, response_refusals


class ScreeningTests(unittest.TestCase):
    def setUp(self):
        self.media=[dict(sha256=x*64,frames=250,fps=24,language='en',format='16:9') for x in 'ab']

    def test_all_profiles_have_balanced_unique_questions(self):
        questions=set()
        for profile in PROFILES:
            with self.subTest(profile=profile):
                packet=make_packet(profile,self.media)
                self.assertEqual([x['order'] for x in packet['slots']].count('BA'),3)
                self.assertEqual([x['order'] for x in packet['slots']].count('AB'),3)
                self.assertIsNone(packet['satisfaction_forecast'])
                questions.add(packet['ask_before_showing_other_version']['lane_question'])
                valid=dict(slot=1,order='AB',first_sha256='a'*64,viewed_frames=250,second_sha256='b'*64,second_viewed_frames=250,
                           played_at_normal_speed=True,sound_heard=True,recorded_before_second=True,preference='neither',
                           **{k:'Actual words go here' for k in QUESTIONS})
                self.assertEqual(response_refusals(packet,valid,human_verified=lambda row:True),[])
                for bad in ({'viewed_frames':12},{'first_sha256':'c'*64},{'order':'BA'},{'second_viewed_frames':249},
                            {'played_at_normal_speed':False},{'sound_heard':False},
                            {'recorded_before_second':False},{'recall':''},{'preference':'predicted'}):
                    with self.subTest(case=bad):
                        self.assertTrue(response_refusals(packet,{**valid,**bad},human_verified=lambda row:True))
                self.assertTrue(response_refusals(packet,valid,human_verified=lambda row:False))
        self.assertEqual(len(questions),6)

    def test_invalid_or_mismatched_sources_rejected(self):
        for false in ({'sha256':'stale'},{'frames':False},{'fps':25},{'language':'bn'},{'format':'9:16'},{'sha256':'a'*64}):
            vals=deepcopy(self.media)
            vals[1].update(false)
            with self.subTest(case=false),self.assertRaises(ValueError):
                make_packet('earth_flagship',vals)


if __name__=='__main__':
    unittest.main()
