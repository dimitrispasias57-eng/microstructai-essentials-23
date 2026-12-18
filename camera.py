"""Bounded camera calibration through the preserved RBC engine. No shared preset changes."""
import json
import math
import time
from types import FunctionType

import backend as b


import numpy as np
import pandas as pd


NAME = 'Camera calibration'
LIMIT = ('Setup-specific RBC research presets only. An exploratory score is not independent validation. '
         'Candidates may disable maximum-gap filtering. No setting is applied automatically.')
DEMO = 'Synthetic software check'
CONTROL = 'Positive and negative controls'
POSITIVE = 'Positive only'


def fixtures():
    positive = b.fixture_frames(5)
    negative = [(f'control_{i}.png', b.native.png_bytes(np.full((128, 160), 45+i, dtype=np.uint8)))
                for i in range(4)]
    return positive, negative


def presets(engine):
    # The recording interface only accepts scalar presets. Complex profiles remain separate.
    return [k for k, v in engine.DEFAULT_CAMERA_PRESETS.items()
            if all(isinstance(value, (str, int, float, bool)) for value in v.values())]


def prepare(positive, negative, config):
    both = positive + negative
    trials = config['trials']
    fps = config['fps']
    if not 2 <= trials <= 12 or not math.isfinite(fps) or not .001 <= fps <= 10000:
        raise ValueError('Choose 2–12 candidates and a documented positive frame rate within the displayed bounds.')
    if len(positive) < 2 or (config['mode'] != POSITIVE and len(negative) < 2):
        raise ValueError('Select at least two frames for each requested sequence.')
    if config['mode'] == POSITIVE and negative:
        raise ValueError('Select the two-control workflow to use a negative sequence.')
    if config['start'] is not None and not 1 <= config['start'] <= len(positive):
        raise ValueError('Visual start must be inside the positive sequence.')
    if len(both) > 40 or sum(len(raw) for _, raw in both) > 32*1024**2:
        raise ValueError('Calibration accepts at most 40 frames and 32 MiB combined. Use a smaller complete control recording.')
    if trials * len(both) > 120:
        raise ValueError('This search exceeds 120 frame evaluations. Reduce the candidate count.')
    groups = [b.decode_batch(positive), b.decode_batch(negative) if negative else []]
    frames = groups[0] + groups[1]
    if len({(f['image'].shape, str(f['image'].dtype)) for f in frames}) != 1:
        raise ValueError('Both controls must use the same dimensions, channels and bit depth.')
    if {r['sha256'] for r in groups[0]} & {r['sha256'] for r in groups[1]}:
        raise ValueError('The controls share identical image files. Supply independent control sequences.')
    if sum(f['image'].size for f in frames)*trials > 12_000_000:
        raise ValueError('The search exceeds 12 million channel-pixels across trials. Reduce the candidate count or use local analysis.')
    if config['base'] not in presets(b.rbc_engine()):
        raise ValueError('Choose a supported acquisition preset.')
    return groups


def run(groups, config):
    engine = b.rbc_engine()
    name = config['base']
    synthetic = config['mode'] == DEMO or config.get('synthetic', False)
    args = dict(calibrationInputMethod='Upload image files', basePresetName=name,
                maxCalibrationTrials=config['trials'], userStartFrame=config['start'],
                presetName='Synthetic test only' if synthetic else config['name'],
                calibrationMode=config['mode'], negativeControlType=config['control'],
                cameraSetupNotes=f"Base preset {name}. Recorded rate {config['fps']} frames/s.",
                presetUserNotes='Software fixture only' if synthetic else 'Review overlays before any research use.')
    sources = {}
    for kind, group in zip(('positive', 'negative'), groups):
        sources[kind] = [dict(name=f['name'], sha256=f['sha256']) for f in group]
        args[kind+'Uploads'] = [b.Upload(f['name'], f['payload']) for f in group]

    # The original entry point reads FPS only from its selected preset. Bind its exact
    # code to a private preset map for this invocation. Never edit the cached engine.
    fn = engine.run_camera_calibration
    local_presets = dict(engine.DEFAULT_CAMERA_PRESETS)
    local_presets[name] = dict(local_presets[name], matlab_fps=config['fps'])
    scoped = FunctionType(fn.__code__, dict(fn.__globals__, DEFAULT_CAMERA_PRESETS=local_presets),
                          fn.__name__, fn.__defaults__, fn.__closure__)
    t = time.monotonic()
    with b.ENGINE_LOCK:
        res = scoped(args)
    elapsed = time.monotonic() - t
    df = res['calibrationResults'].copy()
    if len(df) != config['trials'] or set(df.candidateID) != set(range(1, config['trials']+1)):
        raise ValueError('Incomplete candidate grid. No recommendation exported. '+ ' '.join(res['warnings'][:2]))
    if not np.isfinite(df.calibrationScore).all():
        raise ValueError('A score is unavailable. No recommendation exported.')
    if 'maxGapAreaFilterOption' in df:
        df['maxGapAreaFilterOption'] = df['maxGapAreaFilterOption'].astype('string')
    settings = res['recommendedSettings']
    winner = int(res['bestRow']['candidateID'])
    warnings = list(res['warnings'])
    return res, df, winner
