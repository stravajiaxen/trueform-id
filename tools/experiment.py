"""Small, Blender-independent experiment journal and artifact helpers.

Fitters own their mathematical objectives. This module records their evidence,
never reruns a solver or infers an unobserved result.
"""
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path


def relative_artifact(folder, path):
    return Path(os.path.relpath(Path(path).resolve(), Path(folder).resolve())).as_posix()


def fingerprint(path):
    path = Path(path)
    with path.open('rb') as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return {'name': path.name, 'sha256': digest.hexdigest(), 'bytes': path.stat().st_size}


class Recorder:
    """Append events immediately; state scores refer to specific evaluation IDs."""
    def __init__(self, folder, parameter_ids, *, comparison_source="predicted_surface"):
        self.comparison_source = comparison_source
        self.folder = Path(folder)
        self.path = self.folder / 'history.jsonl'
        self.parameter_ids = list(parameter_ids)
        self.started = time.monotonic()
        self.started_at = datetime.now(timezone.utc).isoformat()
        self.sequence = 0
        self.evaluations = 0
        self.best = None
        self.best_feasible = None
        self.path.open('x', encoding='utf-8').close()

    def event(self, kind, **fields):
        self.sequence += 1
        row = dict(event_id=self.sequence, kind=kind,
                   elapsed_s=time.monotonic()-self.started, **fields)
        with self.path.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(row, allow_nan=False)+'\n')
        return row

    def vector(self, values):
        values = list(values)
        if len(values) != len(self.parameter_ids):
            raise ValueError('Parameter vector length mismatch')
        return dict(zip(self.parameter_ids, map(float, values)))

    def score(self, values, total, components, phase, *, iteration=None, source='predicted_surface'):
        self.evaluations += 1
        total = float(total)
        # Only comparable solver-objective evaluations compete for numerical best.
        best = self.best
        if source == self.comparison_source and (best is None or total < best['value']):
            best = dict(value=total, evaluation=self.evaluations)
        row = self.event('objective_evaluation', evaluation=self.evaluations,
                         phase=phase, iteration=iteration, value=total,
                         components=components, parameters=self.vector(values),
                         source=source, best_so_far=best['value'] if best else None)
        if source == self.comparison_source and best['evaluation'] == self.evaluations:
            self.best = row
        return row

    def validation(self, score, checks, phase, **fields):
        # A skipped check is not a pass. Applicable scope is supplied by the fitter.
        statuses = [c['status'] for c in checks]
        feasible = False if 'failed' in statuses else True if statuses and all(s == 'passed' for s in statuses) else None
        row = self.event('validation', evaluation=score['evaluation'], phase=phase,
                         feasible=feasible, checks=checks, **fields)
        if feasible and score['source']==self.comparison_source and (self.best_feasible is None or score['value'] < self.best_feasible['value']):
            self.best_feasible = score
        return row

    def state(self, score, label, **artifacts):
        return dict(label=label, evaluation=score['evaluation'], parameters=score['parameters'],
                    objective=dict(value=score['value'], components=score['components'], source=score['source']),
                    **artifacts)
