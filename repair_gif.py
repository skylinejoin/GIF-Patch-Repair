"""Mask-based local GIF repair: opaque RGB animations only."""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import tempfile

import cv2
import numpy as np
from PIL import Image

MAX_TOTAL_PIXELS = 32_000_000


def load_gif(path: Path):
    with Image.open(path) as im:
        if im.format != 'GIF':
            raise ValueError('Input must be a GIF.')
        if im.width * im.height * im.n_frames > MAX_TOTAL_PIXELS:
            raise ValueError('Animation exceeds the total decoded pixel limit.')
        loop = im.info.get('loop')
        frames, durations = [], []
        for i in range(im.n_frames):
            im.seek(i)
            rgba = np.array(im.convert('RGBA'))
            if np.any(rgba[:, :, 3] != 255):
                raise ValueError('Transparent GIFs are not supported in this version.')
            frames.append(rgba[:, :, :3].copy())
            durations.append(im.info.get('duration', 0))
    return frames, durations, loop


def load_mask(path: Path, shape):
    with Image.open(path) as im:
        if im.size != (shape[1], shape[0]):
            raise ValueError(f'Mask size must match GIF canvas: {path.name}')
        return np.where(np.array(im.convert('L')) >= 128, 255, 0).astype(np.uint8)


def estimate_transforms(frames, anchor, min_inliers=12):
    if min_inliers < 4:
        raise ValueError('Minimum inliers must be at least 4.')
    sift = cv2.SIFT_create(nfeatures=1500)
    gray = lambda f: cv2.cvtColor(f, cv2.COLOR_RGB2GRAY)
    k0, d0 = sift.detectAndCompute(gray(frames[0]), anchor)
    if d0 is None or len(k0) < min_inliers:
        raise ValueError('Reference anchor has too few SIFT features.')
    transforms = [np.eye(2, 3, dtype=np.float64)]
    counts = [len(k0)]
    matcher = cv2.BFMatcher(cv2.NORM_L2)
    for i, frame in enumerate(frames[1:], 1):
        k, d = sift.detectAndCompute(gray(frame), None)
        if d is None or len(d) < 2:
            raise ValueError(f'Frame {i}: too few target features.')
        good = [pair[0] for pair in matcher.knnMatch(d0, d, k=2)
                if len(pair) == 2 and pair[0].distance < .7 * pair[1].distance]
        if len(good) < min_inliers:
            raise ValueError(f'Frame {i}: insufficient feature matches.')
        a = np.float32([k0[m.queryIdx].pt for m in good])
        b = np.float32([k[m.trainIdx].pt for m in good])
        matrix, inliers = cv2.estimateAffinePartial2D(
            a, b, method=cv2.RANSAC, ransacReprojThreshold=2.0)
        count = int(inliers.sum()) if inliers is not None else 0
        if matrix is None or not np.isfinite(matrix).all() or count < min_inliers or count / len(good) < .5:
            raise ValueError(f'Frame {i}: unreliable alignment ({count}/{len(good)} inliers).')
        scale = math.hypot(matrix[0, 0], matrix[1, 0])
        if not .5 <= scale <= 2:
            raise ValueError(f'Frame {i}: unexpected alignment scale {scale:.3f}.')
        transforms.append(matrix)
        counts.append(count)
    return transforms, counts


def repair_frames(frames, edit, protect=None, anchor=None, radius=3, min_inliers=12):
    if not math.isfinite(radius) or not 1 <= radius <= 20:
        raise ValueError('Inpaint radius must be between 1 and 20.')
    h, w = frames[0].shape[:2]
    if not np.any(edit):
        raise ValueError('Repair mask is empty.')
    if protect is None:
        protect = np.zeros_like(edit)
    if anchor is None:
        matrices = [np.eye(2, 3)] * len(frames)
        counts = [None] * len(frames)
    else:
        # Do not track features that will be repaired.
        anchor = anchor.copy()
        anchor[edit > 0] = 0
        matrices, counts = estimate_transforms(frames, anchor, min_inliers)
    output, stats = [], []
    for i, (frame, matrix, count) in enumerate(zip(frames, matrices, counts)):
        def warp(mask):
            return cv2.warpAffine(mask, matrix, (w, h), flags=cv2.INTER_NEAREST,
                                  borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        allowed = warp(edit)
        allowed[warp(protect) > 0] = 0
        if not np.any(allowed):
            raise ValueError(f'Frame {i}: no repairable pixels remain after mask/protection.')
        if np.all(allowed):
            raise ValueError(f'Frame {i}: inpainting requires unmasked context.')
        repaired = cv2.inpaint(frame, allowed, radius, cv2.INPAINT_TELEA)
        # Explicitly enforce the lossless working-frame edit boundary.
        out = frame.copy()
        out[allowed > 0] = repaired[allowed > 0]
        output.append(out)
        stats.append({'frame': i, 'masked_pixels': int(np.count_nonzero(allowed)),
                      'changed_pixels': int(np.count_nonzero(np.any(out != frame, axis=2))),
                      'alignment_inliers': count, 'transform': matrix.tolist()})
    return output, stats


def publish_completed_file(temp_path: Path, output: Path):
    """Atomically publish a complete sibling file without replacing any name.

    Windows rename fails if the destination exists. POSIX rename would replace
    it, so use an atomic hard link instead. Unsupported filesystems fail closed.
    """
    if os.name == 'nt':
        os.rename(temp_path, output)
    else:
        os.link(temp_path, output)


def save_gif(frames, durations, loop, output: Path):
    # Sample all frames at a bounded total pixel count for a common palette.
    per_frame = max(1, 250_000 // len(frames))
    samples = []
    for f in frames:
        pixels = f.reshape(-1, 3)
        stride = max(1, math.ceil(len(pixels) / per_frame))
        samples.append(pixels[::stride])
    sample = np.concatenate(samples).reshape(1, -1, 3)
    palette = Image.fromarray(sample).quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    indexed = [Image.fromarray(f).quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    if output.exists():
        raise FileExistsError(f'Output already exists: {output}')
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(suffix='.gif', dir=output.parent)
    os.close(fd)
    try:
        options = dict(save_all=True, append_images=indexed[1:], duration=durations,
                       disposal=2, optimize=False)
        if loop is not None:
            options['loop'] = loop
        indexed[0].save(tmp, **options)
        with Image.open(tmp) as check:
            if check.size != (frames[0].shape[1], frames[0].shape[0]) or check.n_frames != len(frames):
                raise ValueError('GIF encoder merged frames or changed dimensions; output not published.')
            if check.info.get('loop') != loop:
                raise ValueError('GIF loop metadata changed; output not published.')
            actual = []
            for i in range(check.n_frames):
                check.seek(i)
                actual.append(check.info.get('duration', 0))
            if actual != durations:
                raise ValueError('GIF timing changed; output not published.')
        # Surface a delayed write failure before publishing. Close all handles
        # before moving/linking the complete file (including on Windows).
        with open(tmp, 'r+b') as staged:
            os.fsync(staged.fileno())
        publish_completed_file(Path(tmp), output)
    finally:
        # Windows rename consumes the temporary name; POSIX link keeps it.
        Path(tmp).unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('input', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--mask', type=Path, required=True, help='White = repair region in first frame.')
    p.add_argument('--protect', type=Path, help='White = protected region in first frame.')
    p.add_argument('--anchor', type=Path, help='White = SIFT tracking region; omit for stationary masks.')
    p.add_argument('--radius', type=float, default=3)
    p.add_argument('--min-inliers', type=int, default=12)
    args = p.parse_args()
    try:
        if args.output.resolve() == args.input.resolve() or args.output.exists():
            raise ValueError('Choose a new output path; input and existing files are never overwritten.')
        if args.output.suffix.lower() != '.gif':
            raise ValueError('Output extension must be .gif.')
        frames, durations, loop = load_gif(args.input)
        mask = load_mask(args.mask, frames[0].shape)
        protect = load_mask(args.protect, frames[0].shape) if args.protect else None
        anchor = load_mask(args.anchor, frames[0].shape) if args.anchor else None
        clean, stats = repair_frames(frames, mask, protect, anchor, args.radius, args.min_inliers)
        save_gif(clean, durations, loop, args.output)
        print(json.dumps({'frames': len(frames), 'durations_ms': durations, 'loop': loop,
                          'edits': stats}, indent=2))
    except (ValueError, OSError, cv2.error) as exc:
        p.exit(1, f'Error: {exc}\n')


if __name__ == '__main__':
    main()
