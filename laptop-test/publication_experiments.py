"""Reproducible offline experiments. No private gallery, devices or messaging.

Run with laptop-test/.venv/Scripts/python.exe. Public fixture perturbations are
functional probes, not independent identities or held-out accuracy trials.
"""
from pathlib import Path
import contextlib
from datetime import datetime
import hashlib
import io
import json
import platform
import socketserver
import sys
from threading import Thread
import time
import unittest

import cv2
import numpy as np
import face_recognition_demo as faces
from recognition_policy import StableRecognizer
from rover_control import RoverControl
from test_rover_app import ESP32Stub

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / 'docs/reports/publication/experiments'


def summary(values):
    return {key: round(float(value), 3) for key, value in
            zip(('median', 'p95', 'max'), (np.median(values), np.percentile(values, 95), max(values)))}


def wait(predicate, seconds=4):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(.001)
    raise RuntimeError('Local simulation timed out')


class TimedCommands(list):
    def append(self, value):
        super().append((time.perf_counter(), value))


def control_experiments():
    server = socketserver.TCPServer(('127.0.0.1', 0), ESP32Stub)
    server.commands = TimedCommands()
    Thread(target=server.serve_forever, daemon=True).start()
    rover = RoverControl('127.0.0.1', port=server.server_address[1])
    output = {}
    try:
        wait(lambda: rover.status == 'Connected')
        for mode in ('input_lease_expiry', 'explicit_stop'):
            samples = []
            for _ in range(30):
                start_index = len(server.commands)
                requested = time.perf_counter()
                assert rover.hold('F')
                wait(lambda: any(c == 'F' for _, c in server.commands[start_index:]))
                if mode == 'explicit_stop':
                    requested = time.perf_counter()
                    rover.stop()
                wait(lambda: any(c == 'S' for _, c in server.commands[start_index:]))
                stopped = next(t for t, c in server.commands[start_index:] if c == 'S')
                samples.append((stopped - requested) * 1000)
            output[mode] = {'trials': len(samples), 'milliseconds': summary(samples), 'raw_ms': samples}
        rover.stop()
        server.reply_to_ping = False
        before = time.perf_counter()
        wait(lambda: rover.status.startswith('Connection lost'), 5)
        output['missing_pong'] = {'trials': 1, 'disconnect_observed_ms': round((time.perf_counter()-before)*1000, 3),
                                  'new_motion_rejected': not rover.hold('F'),
                                  'clock_origin': 'Pong replies disabled; includes wait to next ping'}
    finally:
        rover.close()
        server.shutdown()
        server.server_close()
    output['scope'] = 'Real localhost WebSocket; software STOP receipt, not wheel motion or firmware watchdog timing'
    return output


def policy_probes():
    gallery = {'A': 1, 'B': 1}
    row = np.array([0, 0, 100, 100], dtype=np.float32)
    scenarios = {
        'stable_known': ['A']*8,
        'isolated_false_label': ['Unknown', 'A', 'Unknown', 'Unknown'],
        'persistent_false_label': ['B']*8,
        'alternating_identities': ['A', 'B']*4,
        'unknown_interrupts_confirmation': ['A', 'A', 'Unknown', 'A', 'A', 'A'],
        'poor_quality_interrupts_confirmation': ['A', 'A', 'Too dark', 'A', 'A', 'A'],
    }
    result = {}
    for scenario, labels in scenarios.items():
        stable = StableRecognizer()
        output = [stable.update([(row, label)], gallery, index*.15)[0][1]
                  for index, label in enumerate(labels)]
        first = next((i*.15 for i, label in enumerate(output) if label in gallery), None)
        result[scenario] = {'input': labels, 'output': output, 'first_label_seconds': first}
    return {'scope': 'Scripted candidate labels at 150-ms spacing; no model accuracy inference', 'scenarios': result}


def model_probes():
    # Hash checks in FaceEngine prevent silently using a different checkpoint.
    for relative, digest, size in faces.MODELS:
        path = ROOT/'models'/Path(relative).name
        if not path.exists() or path.stat().st_size != size or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise RuntimeError('Cached detector missing or wrong hash; offline run will not download')
    arc = ROOT/'models'/faces.ARCFACE_NAME
    if not arc.exists() or hashlib.sha256(arc.read_bytes()).hexdigest() != faces.ARCFACE_SHA:
        raise RuntimeError('Cached recognizer missing or wrong hash; offline run will not download')
    fixture_dir = ROOT.parent/'tmp/face-smoke'
    image = cv2.imread(str(fixture_dir/'lena.jpg'))
    if image is None:
        return {'unavailable': 'Existing public fixture not found'}
    engine = faces.FaceEngine()
    rows = engine.detect_upright(image)
    selected = max(rows, key=lambda row: float(row[2]*row[3]))
    gallery = {'Fixture_A': np.array([engine.embed(image, selected)])}
    cases = {'original_same_image': image,
             'dark_20_percent': (image*.2).astype(np.uint8),
             'bright_160_percent': np.clip(image*1.6, 0, 255).astype(np.uint8),
             'blur_sigma_5': cv2.GaussianBlur(image, (0, 0), 5),
             'half_resolution': cv2.resize(image, None, fx=.5, fy=.5),
             'rotation_90': np.ascontiguousarray(np.rot90(image)),
             'empty': np.zeros_like(image)}
    other = cv2.imread(str(fixture_dir/'messi_close.jpg'))
    if other is not None:
        cases['unenrolled_public_fixture'] = other
    output = {}
    for name, frame in cases.items():
        # Warm-up and fresh state make orientation scan phases repeatable.
        engine.frame_index, engine.orientation = 0, 0
        engine.identify_faces(frame, gallery)
        engine.frame_index, engine.orientation = 0, 0
        times, results = [], []
        for _ in range(24):
            before = time.perf_counter()
            found = engine.identify_faces(frame, gallery)
            times.append((time.perf_counter()-before)*1000)
            results.append(['known' if label in gallery else 'unknown' if label == 'Unknown' else 'quality_rejected'
                            for _, label in found])
        counts = {category: sum(category in row for row in results)
                  for category in ('known', 'unknown', 'quality_rejected')}
        output[name] = {'width': frame.shape[1], 'height': frame.shape[0], 'repeats': len(times),
                        'analysis_ms': summary(times), 'calls_with_category': counts,
                        'calls_with_no_detections': sum(not row for row in results), 'raw_ms': times}
    return {'scope': 'Enrollment from the original fixture; transformed/repeated same images are dependent functional probes, not accuracy data',
            'opencv_threads': cv2.getNumThreads(), 'device': 'CPU', 'cases': output,
            'fixture_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in (fixture_dir/'lena.jpg', fixture_dir/'messi_close.jpg') if p.exists()},
            'model_sha256': {'yunet': faces.MODELS[0][1], 'arcface': faces.ARCFACE_SHA}}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    report = {'date_local': datetime.now().astimezone().isoformat(),
              'python': sys.version, 'executable': sys.executable, 'opencv': cv2.__version__,
              'numpy': np.__version__, 'platform': platform.platform(), 'processor': platform.processor(),
              'real_devices_contacted': False, 'real_messages_sent': False, 'private_gallery_loaded': False}
    stream = io.StringIO()
    suite = unittest.defaultTestLoader.discover(str(ROOT), pattern='test_*.py')
    with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    (OUT/'regression-tests.txt').write_text(stream.getvalue(), encoding='utf-8')
    report['regression'] = {'run': result.testsRun, 'failures': len(result.failures),
                            'errors': len(result.errors), 'skipped': len(result.skipped), 'success': result.wasSuccessful()}
    for name, fn in (('control', control_experiments), ('temporal_policy', policy_probes), ('model', model_probes)):
        print('Running', name, flush=True)
        try:
            report[name] = fn()
        except Exception as exc:
            report[name] = {'error': type(exc).__name__ + ': ' + str(exc)}
        (OUT/'software-results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k not in ('model', 'temporal_policy')}, indent=2))
    return int(not result.wasSuccessful() or any('error' in report.get(k, {}) for k in ('control', 'model')))


if __name__ == '__main__':
    raise SystemExit(main())
