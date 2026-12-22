from pathlib import Path
import errno
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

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

    def test_failed_sync_never_publishes_output(self):
        dst = self.dir / 'sync-failed.gif'
        before = set(self.dir.iterdir())
        with patch('repair_gif.os.fsync', side_effect=OSError(errno.ENOSPC, 'simulated disk full')):
            with self.assertRaises(OSError):
                save_gif(self.frames, self.durations, 2, dst)
        self.assertFalse(dst.exists())
        self.assertEqual(set(self.dir.iterdir()), before)

    def test_late_destination_is_not_overwritten(self):
        dst = self.dir / 'late.gif'
        before = set(self.dir.iterdir())
        operation_name = 'rename' if os.name == 'nt' else 'link'
        operation = getattr(os, operation_name)

        def race(staged, output):
            Path(output).write_bytes(b'created by another writer')
            return operation(staged, output)

        with patch(f'repair_gif.os.{operation_name}', side_effect=race):
            with self.assertRaises(FileExistsError):
                save_gif(self.frames, self.durations, 2, dst)
        self.assertEqual(dst.read_bytes(), b'created by another writer')
        self.assertEqual(set(self.dir.iterdir()), before | {dst})

    def test_unsupported_publication_fails_without_partial_output(self):
        dst = self.dir / 'unsupported.gif'
        before = set(self.dir.iterdir())
        operation_name = 'rename' if os.name == 'nt' else 'link'
        with patch(f'repair_gif.os.{operation_name}',
                   side_effect=OSError(errno.EOPNOTSUPP, 'simulated unsupported publication')):
            with self.assertRaises(OSError):
                save_gif(self.frames, self.durations, 2, dst)
        self.assertFalse(dst.exists())
        self.assertEqual(set(self.dir.iterdir()), before)

    def test_demo_generator_preflights_all_four_outputs(self):
        for name in ('input.gif', 'mask.png', 'protect.png', 'anchor.png'):
            with self.subTest(filename=name):
                folder = self.dir / name.replace('.', '-')
                folder.mkdir()
                sentinel = folder / name
                sentinel.write_bytes(b'existing content')
                with self.assertRaises(FileExistsError):
                    generate(folder)
                self.assertEqual(sentinel.read_bytes(), b'existing content')
                self.assertEqual(set(folder.iterdir()), {sentinel})

    def test_demo_generator_rejects_late_existing_file(self):
        folder = self.dir / 'demo-race'
        folder.mkdir()
        target = folder / 'input.gif'
        original_open = Path.open

        def race(path, mode='r', *args, **kwargs):
            if path == target and mode == 'xb':
                with original_open(target, 'xb') as other:
                    other.write(b'late content')
            return original_open(path, mode, *args, **kwargs)

        with patch.object(Path, 'open', race):
            with self.assertRaises(FileExistsError):
                generate(folder)
        self.assertEqual(target.read_bytes(), b'late content')
        self.assertEqual(set(folder.iterdir()), {target})

    def test_cli(self):
        root=Path(__file__).resolve().parents[1]; dst=self.dir/'cli.gif'
        p=subprocess.run([sys.executable,str(root/'repair_gif.py'),str(self.dir/'input.gif'),str(dst),'--mask',str(self.dir/'mask.png'),'--protect',str(self.dir/'protect.png'),'--anchor',str(self.dir/'anchor.png')],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr); self.assertTrue(dst.exists())
        self.assertEqual(load_gif(dst)[1],self.durations)

if __name__=='__main__': unittest.main()
