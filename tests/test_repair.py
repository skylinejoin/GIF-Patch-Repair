from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import cv2
import numpy as np
from PIL import Image

from repair_gif import load_gif, load_mask, repair_frames, save_gif
from examples.generate_demo import generate


class RepairTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.dir = Path(self.temp.name)
        self.frames, self.clean, self.transforms, self.edit, self.protect, self.anchor, self.durations = generate(self.dir)

    def tearDown(self):
        self.temp.cleanup()

    def test_alignment_and_protection(self):
        out, stats = repair_frames(self.frames, self.edit, self.protect, self.anchor)
        for i, (before, after, expected, matrix, stat) in enumerate(zip(self.frames, out, self.clean, self.transforms, stats)):
            np.testing.assert_allclose(stat['transform'], matrix, atol=0.8)
            m = np.asarray(stat['transform'])
            w, h = before.shape[1], before.shape[0]
            a = cv2.warpAffine(self.edit, m, (w,h), flags=cv2.INTER_NEAREST)>0
            p = cv2.warpAffine(self.protect, m, (w,h), flags=cv2.INTER_NEAREST)>0
            np.testing.assert_array_equal(before[~a | p], after[~a | p])
            old = np.abs(before.astype(float)-expected).sum()
            new = np.abs(after.astype(float)-expected).sum()
            self.assertLess(new, old * .55, f'Frame {i}')

    def test_static_edit_boundary(self):
        out, _ = repair_frames(self.frames[:1], self.edit, self.protect)
        np.testing.assert_array_equal(out[0][(self.edit==0)|(self.protect>0)], self.frames[0][(self.edit==0)|(self.protect>0)])

    def test_unreliable_tracking_fails(self):
        with self.assertRaisesRegex(ValueError, 'features'):
            repair_frames([self.frames[0], np.zeros_like(self.frames[0])], self.edit, anchor=self.anchor)

    def test_empty_and_protected_masks_fail(self):
        with self.assertRaises(ValueError): repair_frames(self.frames, np.zeros_like(self.edit))
        with self.assertRaises(ValueError): repair_frames(self.frames, self.edit, self.edit)

    def test_transparency_rejected(self):
        img = Image.new('RGBA',(20,20),(0,0,0,0)); path=self.dir/'transparent.gif'; img.save(path)
        with self.assertRaisesRegex(ValueError, 'Transparent'): load_gif(path)

    def test_mask_size(self):
        with self.assertRaisesRegex(ValueError, 'Mask size'): load_mask(self.dir/'mask.png',(20,20,3))

    def test_metadata_and_existing_file(self):
        frames, durations, loop = load_gif(self.dir/'input.gif')
        out, _ = repair_frames(frames,self.edit,self.protect,self.anchor)
        dst=self.dir/'out.gif'; save_gif(out,durations,loop,dst)
        actual, times, repeats = load_gif(dst)
        self.assertEqual((len(actual),times,repeats),(4,self.durations,2))
        self.assertEqual(actual[0].shape,frames[0].shape)
        old=dst.read_bytes()
        with self.assertRaises(FileExistsError): save_gif(out,durations,loop,dst)
        self.assertEqual(old,dst.read_bytes())

    def test_no_loop_metadata(self):
        dst=self.dir/'once.gif'; save_gif(self.frames,self.durations,None,dst)
        self.assertIsNone(load_gif(dst)[2])

    def test_cli(self):
        root=Path(__file__).resolve().parents[1]; dst=self.dir/'cli.gif'
        p=subprocess.run([sys.executable,str(root/'repair_gif.py'),str(self.dir/'input.gif'),str(dst),'--mask',str(self.dir/'mask.png'),'--protect',str(self.dir/'protect.png'),'--anchor',str(self.dir/'anchor.png')],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr); self.assertTrue(dst.exists())
        self.assertEqual(load_gif(dst)[1],self.durations)

if __name__=='__main__': unittest.main()
