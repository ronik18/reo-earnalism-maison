"""Synthetic offline provenance/timestamp controls; no renders or acceptance."""
from copy import deepcopy
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest

from PIL import Image
import mv3_batch_manifest as batch


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.code,self.data,self.frames=[self.root/name for name in ('code','data','frames')]
        for folder in (self.code,self.data,self.frames):folder.mkdir()
        (self.code/'earth_scene.py').write_text("sc.cycles.seed = v['seed']\nsc.cycles.use_animated_seed = False\n")
        for name in ('earth_spec.py','atmosphere_pass.py'):(self.code/name).write_text('# synthetic code\n')
        self.code_pins={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in self.code.iterdir()}
        self.inputs={}
        for name in sorted(batch.MAPS):
            Image.new('RGB',(8,4),(20,40,60)).save(self.data/name)
            self.inputs[name]={k:v for k,v in batch._image(self.data/name).items() if k in ('sha256','decoded_sha256','mode','size')}
        self.spec=self.root/'spec.json'
        self.spec.write_text(json.dumps(dict(name='mv-3',seed=414,render=dict(width=2560,height=1440,samples=48))))
        shot_sha=hashlib.sha256(self.spec.read_bytes()).hexdigest()
        self.meta=self.root/'METADATA';self.meta.write_text('Name: bpy\nVersion: 5.3.1\n')
        self.start=datetime(2026,12,18,8,tzinfo=timezone.utc).timestamp()
        base=dict(shot_sha256=shot_sha,code_pins=self.code_pins,input_pins=self.inputs,pid=101)
        self.first=dict(deepcopy(base),frames_requested=[1,48],started_at=datetime.fromtimestamp(self.start,timezone.utc).isoformat(),frames={})
        self.restart=dict(deepcopy(base),pid=102,frames_requested=[3,54],started_at=datetime.fromtimestamp(self.start+3600,timezone.utc).isoformat(),frames={})
        self.proof=dict(deepcopy(base),pid=103,frames_requested=[430,430],started_at=datetime.fromtimestamp(self.start+1800,timezone.utc).isoformat(),frames={})
        for n,offset,receipt in ((1,3,self.first),(2,4,self.first),(3,3603,self.restart),(430,1803,self.proof)):
            self.frame(n,self.start+offset,receipt)
        # The restart preserves old frames but did not produce them.
        self.restart['frames'].update(deepcopy(self.first['frames']))
        self.restart['frames'].update(deepcopy(self.proof['frames']))
        self.receipts=[self.root/name for name in ('original.json','restart.json','proof.json')]
        self.save()

    def frame(self,n,mtime,receipt):
        p=self.frames/f'mv-3_{n:04d}.png'
        Image.new('RGB',(2560,1440),(n%256,20,30)).save(p)
        os.utime(p,(mtime,mtime))
        actual=batch._image(p)
        receipt['frames'][str(n)]=dict(PNG_sha256=actual['sha256'],RGB_sha256=actual['decoded_sha256'],bytes=actual['bytes'],
            timing=dict(frame=n,w=2560,h=1440,samples=48,engine='CYCLES-CPU',surface_seconds=.1,atmosphere_seconds=.2))

    def save(self):
        for p,doc in zip(self.receipts,(self.first,self.restart,self.proof)):
            p.write_text(json.dumps(doc))

    def build(self,**changes):
        args=dict(receipts=self.receipts,spec=self.spec,code_dir=self.code,data_dir=self.data,frames_dir=self.frames,
                  first=1,last=3,blender_metadata=self.meta)
        args.update(changes)
        return batch.build_manifest(**args)

    def test_complete_native_manifest_preserves_process_boundaries_and_timing_limits(self):
        result=self.build()
        self.assertEqual(result['completed_count'],3)
        self.assertFalse(result['accepted'])
        self.assertEqual(result['byte_and_pin_validation'],'COMPLETE')
        self.assertTrue(result['status'].startswith('HOLD'))
        one,two,three=result['frames']
        self.assertEqual([r['timing']['filesystem_completion_interval_seconds'] for r in (one,two,three)],[3,1,3])
        self.assertEqual([r['timing']['first_frame_of_process'] for r in (one,two,three)],[True,False,True])
        self.assertEqual(three['producer_pid'],102)
        self.assertEqual(three['timing']['stage_total_seconds'],.3)
        self.assertIsNone(three['timing']['full_frame_monotonic_wall_seconds'])
        self.assertIsNone(three['timing']['startup_seconds'])
        self.assertEqual(three['blender']['blender_version'],'5.3.1')
        self.assertNotIn(str(self.root),json.dumps(result))
        self.assertNotIn('https:',json.dumps(result))
        proof=self.build(first=430,last=430)['frames'][0]
        self.assertEqual(proof['producer_pid'],103)
        self.assertEqual(proof['timing']['filesystem_completion_interval_seconds'],3)

    def test_missing_frame_refuses_complete_batch_without_waiting(self):
        with self.assertRaisesRegex(batch.Refused,'frame 4'):self.build(last=4)
        (self.frames/'mv-3_0002.png').unlink()
        with self.assertRaises(batch.Refused):self.build()

    def test_tampered_png_or_decoded_hash_refuses(self):
        p=self.frames/'mv-3_0002.png';p.write_bytes(p.read_bytes()+b'tampered')
        with self.assertRaisesRegex(batch.Refused,'pin mismatch'):self.build()
        self.frame(2,self.start+4,self.first);self.first['frames']['2']['RGB_sha256']='0'*64;self.save()
        with self.assertRaisesRegex(batch.Refused,'pin mismatch'):self.build()

    def test_wrong_native_dimensions_mode_or_incomplete_png_refuses(self):
        p=self.frames/'mv-3_0002.png'
        for mode,size in (('RGB',(1280,720)),('RGBA',(2560,1440))):
            Image.new(mode,size).save(p)
            with self.subTest(mode=mode,size=size):
                with self.assertRaisesRegex(batch.Refused,'native RGB'):self.build()
        p.write_bytes(b'not PNG')
        with self.assertRaises(OSError):self.build()

    def test_changed_inputs_code_spec_and_receipt_pins_refuse(self):
        p=self.data/'day_8192.png';old=p.read_bytes();p.write_bytes(old+b'changed')
        with self.assertRaisesRegex(batch.Refused,'map file/decode'):self.build()
        p.write_bytes(old)
        code=self.code/'earth_scene.py';old=code.read_bytes();code.write_bytes(old+b'# changed')
        with self.assertRaisesRegex(batch.Refused,'code pin mismatch'):self.build()
        code.write_bytes(old)
        self.restart['input_pins']['day_8192.png']['sha256']='0'*64;self.save()
        with self.assertRaisesRegex(batch.Refused,'different code/input'):self.build()
        self.restart['input_pins']=deepcopy(self.inputs);self.save()
        self.spec.write_text(self.spec.read_text()+'\n')
        with self.assertRaisesRegex(batch.Refused,'spec binding'):self.build()

    def test_stale_png_zero_interval_and_impossible_stage_total_refuse(self):
        p=self.frames/'mv-3_0003.png';os.utime(p,(self.start+1,self.start+1))
        with self.assertRaisesRegex(batch.Refused,'stale'):self.build()
        os.utime(p,(self.start+3603,self.start+3603))
        p=self.frames/'mv-3_0002.png';os.utime(p,(self.start+3,self.start+3))
        with self.assertRaisesRegex(batch.Refused,'nonpositive'):self.build()
        os.utime(p,(self.start+4,self.start+4))
        self.first['frames']['2']['timing']['surface_seconds']=100;self.save()
        with self.assertRaisesRegex(batch.Refused,'stage-inconsistent'):self.build()

    def test_preserved_row_does_not_make_restart_a_producer_and_duplicate_owner_refuses(self):
        self.restart['frames_requested']=[1,54];self.save()
        with self.assertRaisesRegex(batch.Refused,'exactly one producing receipt'):self.build()

    def test_actual_environment_and_pinned_animated_seed_control_required(self):
        self.meta.write_text('Name: bpy\nVersion: 5.2.0\n')
        with self.assertRaisesRegex(batch.Refused,'bpy5.3.1'):self.build()
        self.meta.write_text('Name: bpy\nVersion: 5.3.1\n')
        p=self.code/'earth_scene.py';p.write_text(p.read_text().replace('False','True'))
        digest=hashlib.sha256(p.read_bytes()).hexdigest()
        for run in (self.first,self.restart,self.proof):run['code_pins']['earth_scene.py']=digest
        self.save()
        with self.assertRaisesRegex(batch.Refused,'disabled animated seed'):self.build()
        p.write_text("sc.cycles.seed = v['seed']\nsc.cycles.use_animated_seed = False\nsc.cycles.use_animated_seed = True\n")
        digest=hashlib.sha256(p.read_bytes()).hexdigest()
        for run in (self.first,self.restart,self.proof):run['code_pins']['earth_scene.py']=digest
        self.save()
        with self.assertRaisesRegex(batch.Refused,'without overrides'):self.build()

    def test_explicit_frame_range_never_globs_unreviewed_files(self):
        (self.frames/'mv-3_0000.png').write_bytes(b'unrelated')
        (self.frames/'mv-3_9999.png').write_bytes(b'unrelated')
        self.assertEqual(self.build()['completed_count'],3)
        with self.assertRaises(batch.Refused):self.build(first=0)

    def test_cli_no_output_on_incomplete_evidence(self):
        out=self.root/'manifest.json'
        args=['--first','1','--last','4','--spec',str(self.spec),'--code-dir',str(self.code),
              '--data-dir',str(self.data),'--frames-dir',str(self.frames),'--blender-metadata',str(self.meta),'--output',str(out)]
        for receipt in self.receipts:args.extend(['--receipt',str(receipt)])
        self.assertEqual(batch.main(args),1)
        self.assertFalse(out.exists())


    def test_unlisted_python_module_cannot_be_omitted_from_provenance(self):
        (self.code/'extra_import.py').write_text('# unpinned module\n')
        with self.assertRaisesRegex(batch.Refused,'code closure'):
            self.build()

    def test_cli_never_overwrites_existing_frame_or_checkpoint(self):
        checkpoint=self.root/'checkpoint.json';checkpoint.write_text('{"preserve":true}')
        for out in (self.frames/'mv-3_0001.png',checkpoint):
            before=out.read_bytes()
            args=['--first','1','--last','3','--spec',str(self.spec),'--code-dir',str(self.code),
                  '--data-dir',str(self.data),'--frames-dir',str(self.frames),
                  '--blender-metadata',str(self.meta),'--output',str(out)]
            for receipt in self.receipts:args.extend(['--receipt',str(receipt)])
            with self.subTest(output=out.name):
                self.assertEqual(batch.main(args),1)
                self.assertEqual(out.read_bytes(),before)


if __name__=='__main__':unittest.main()
