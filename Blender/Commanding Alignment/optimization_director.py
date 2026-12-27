"""Run a scheduled Pymoo fit and export an editable Blender result."""

import argparse
import csv
from datetime import datetime
import json
import math
from pathlib import Path
import subprocess
import sys
from time import monotonic
from uuid import uuid4

FOLDER = Path(__file__).resolve().parent
# Load the project's Python 3.8 dependencies before importing NumPy.
sys.path.insert(0, str(FOLDER / '.fit_deps'))

import numpy as np

from optimize_head import N_PARAMS, PARAM_NAMES, SLICES, deform, parameter_parts, project

# Edit these settings to change the next run. Use None for either limit to
# disable it. When both are set, the stage stops at the first limit reached.
CAMERA_MINUTES, CAMERA_GENERATIONS = 1, None
SKULL_MINUTES, SKULL_GENERATIONS = 1, None
EARS_MINUTES, EARS_GENERATIONS = 1, None
FACE_MINUTES, FACE_GENERATIONS = 1, None
JOINT_SHAPE_MINUTES, JOINT_SHAPE_GENERATIONS = 1, None
CHEEK_TUSK_MINUTES, CHEEK_TUSK_GENERATIONS = .30, None
SHAPE_CYCLES = 1
SEED = 42
START_FROM = 'Three-view fit.json'  # Set to None to start from the original sculpt.
RECOLLECT_LANDMARKS = True
RENDER_AT_END = True
STATUS_SECONDS = 30
CONTOUR_WEIGHT = .65
CSV_ROWS_PER_FILE = 100_000
BLENDER_THREADS = 6
BLENDER_EXE = r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'

BASE_BLEND = FOLDER / 'Commanding Camera Study.blend'
BRIDGE = FOLDER / 'blender_fit_bridge.py'
RUNS = FOLDER / 'Optimization runs'
CHECKPOINT = 'Best fit.json'
SHAPE_GROUPS = ('skull', 'ears', 'face')


def schedule(quick):
    stages = [('Camera', ('camera',), CAMERA_MINUTES, CAMERA_GENERATIONS)]
    for cycle in range(1, SHAPE_CYCLES + 1):
        stages.extend([
            (f'Skull {cycle}', ('skull',), SKULL_MINUTES, SKULL_GENERATIONS),
            (f'Ears {cycle}', ('ears',), EARS_MINUTES, EARS_GENERATIONS),
            (f'Face {cycle}', ('face',), FACE_MINUTES, FACE_GENERATIONS),
        ])
    stages.append(('Joint shape', SHAPE_GROUPS, JOINT_SHAPE_MINUTES, JOINT_SHAPE_GENERATIONS))
    if quick:
        return [(name, groups, None, 2) for name, groups, _, _ in stages]
    for name, _, minutes, generations in stages:
        if (minutes is None and generations is None
            or minutes is not None and (not math.isfinite(minutes) or minutes <= 0)
            or generations is not None and
                (type(generations) is not int or generations < 1)):
            raise ValueError(f'{name}: specify at least one positive time or generation limit.')
    return stages


def point_curve_distance(points, curve):
    starts = curve[:-1]
    segments = curve[1:] - starts
    delta = points[:, None, :] - starts
    lengths = np.maximum(np.sum(segments**2, axis=1), 1e-12)
    fractions = np.clip(np.sum(delta * segments, axis=2) / lengths, 0., 1.)
    return np.sqrt(np.min(np.sum((delta - fractions[..., None] * segments)**2, axis=2), axis=1))


class Marks:
    def __init__(self, source, jaw_cheek_only=False, surface_beard=False):
        data = json.loads(source.read_text(encoding='utf-8'))
        self.cameras = data.get('views', {'commanding': data['camera']})
        self.surface_beard = surface_beard
        if surface_beard or jaw_cheek_only:
            data['marks'] = [mark for mark in data['marks'] if mark['object'] != 'beard']
        if surface_beard:
            data['contours'] = [trace for trace in data.get('contours', [])
                                if trace['object'] != 'beard']
        if jaw_cheek_only:
            for mark in data['marks']:
                if mark['group'] in ('jaw','cheeks'):
                    mark['weight'] *= 2.5
            data['contours'] = []
        self.points = np.array([mark['world'] for mark in data['marks']])
        self.targets = np.array([mark['reference'] for mark in data['marks']])
        tags = np.array([mark['object'] for mark in data['marks']])
        weights = np.array([mark['weight'] for mark in data['marks']], dtype=float)
        view_ids = np.array([mark.get('view', 'commanding') for mark in data['marks']])
        if not np.isfinite(weights).all() or (weights < 0).any():
            raise ValueError('Landmark weights must be finite and nonnegative.')
        extras = [name for name in self.cameras if name != 'commanding']
        self.names = PARAM_NAMES + [f'{view}_{name}' for view in extras for name in PARAM_NAMES[:5]]
        self.parts = {'commanding': SLICES['camera']}
        self.parts.update({view: slice(N_PARAMS + 5*i, N_PARAMS + 5*(i+1))
                           for i, view in enumerate(extras)})
        self.view_data = []
        for view, camera in self.cameras.items():
            selected = np.flatnonzero(view_ids == view)
            total = weights[selected].sum()
            if total <= 0:
                raise ValueError(f'{view} needs landmarks with positive weights.')
            self.view_data.append((camera, self.parts[view], selected, weights[selected] / total))

        self.contours = {view: [] for view in self.cameras}
        point_sets = [self.points]
        tag_sets = [tags]
        end = len(self.points)
        for trace in data.get('contours', []):
            samples = np.asarray(trace['world'])
            selected = slice(end, end + len(samples))
            end += len(samples)
            self.contours[trace['view']].append((selected, np.asarray(trace['reference'])))
            point_sets.append(samples)
            tag_sets.append(np.repeat(trace['object'], len(samples)))
        self.points = np.concatenate(point_sets)
        tags = np.concatenate(tag_sets)

        # Each existing deformation control adds a linear displacement. Cache
        # its response once so evaluating a vector never needs a mesh rebuild.
        vectors = np.eye(N_PARAMS)[5:]
        self.basis = np.array([deform(self.points, vector, tags) - self.points
                               for vector in vectors]).reshape(len(vectors), -1)

    def editable(self, groups):
        all_indices = np.arange(len(self.names))
        indices = []
        for group in groups:
            parts = self.parts.values() if group == 'camera' else parameter_parts(group)
            indices.extend(all_indices[part] for part in parts)
        selected = np.concatenate(indices)
        if self.surface_beard:
            legacy = ('beard_', 'tusk_move_', 'tusk_scale_')
            selected = np.array([i for i in selected if not self.names[i].startswith(legacy)])
        return selected

    def bounds(self, indices, initial):
        low, high = np.full(len(indices), -1.), np.full(len(indices), 1.)
        if self.surface_beard:
            for pos, index in enumerate(indices):
                name = self.names[index]
                start = initial[index]
                if name.startswith('tusk_base_'):
                    low[pos], high[pos] = max(-1.,start-.32), min(1.,start+.32)
                if name == 'cheek_projection':
                    high[pos] = max(start, -.12)
                if name == 'lower_cheek_hollow':
                    low[pos] = min(0.,start)
                if name == 'tusk_curve_x':
                    high[pos] = max(start, -.30)
        return low, high

    def components(self, vector):
        displacement = np.einsum('i,ij->j', vector[5:N_PARAMS], self.basis)
        shaped = self.points + displacement.reshape(self.points.shape)
        landmarks, contours = [], []
        for view, (camera, part, selected, weights) in zip(self.cameras, self.view_data):
            projected = project(shaped[selected], camera, vector[part])
            landmarks.append(float(weights @ np.linalg.norm(projected - self.targets[selected], axis=1)))
            scores = []
            for samples, target in self.contours[view]:
                curve = project(shaped[samples], camera, vector[part])
                scores.append(.5 * (point_curve_distance(curve,target).mean()
                                     + point_curve_distance(target,curve).mean()))
            contours.append(float(np.mean(scores)) if scores else 0.)
        return np.asarray(landmarks), np.asarray(contours)

    def errors(self, vector):
        landmarks, contours = self.components(vector)
        return (landmarks + CONTOUR_WEIGHT * contours).tolist()

class CandidateLog:
    def __init__(self, folder, marks):
        self.folder = folder
        self.header = ['evaluation', 'stage', 'generation', 'editable_groups',
                       'elapsed_seconds', 'is_new_best', 'objective_px']
        self.header += [f'{view}_combined_error_px' for view in marks.cameras]
        self.header += marks.names
        self.stream = None
        self.count = 0

    def record(self, stage, generation, groups, seconds, improved, errors, vector):
        if self.count % CSV_ROWS_PER_FILE == 0:
            self.close()
            part = self.count // CSV_ROWS_PER_FILE + 1
            self.stream = (self.folder / f'Candidates {part:03}.csv').open(
                'w', newline='', encoding='utf-8-sig', buffering=65536)
            self.writer = csv.writer(self.stream)
            self.writer.writerow(self.header)
        self.count += 1
        self.writer.writerow([self.count, stage, generation, '+'.join(groups), round(seconds, 3),
                              int(improved), sum(errors), *errors, *vector])

    def flush(self):
        if self.stream:
            self.stream.flush()

    def close(self):
        if self.stream:
            self.stream.close()
            self.stream = None


def run_blender(action, *arguments):
    subprocess.run([BLENDER_EXE, '-b', str(BASE_BLEND), '-t', str(BLENDER_THREADS),
                    '--python-exit-code', '1', '--python', str(BRIDGE), '--',
                    action, *map(str, arguments)], cwd=FOLDER, check=True)


def render(folder, hide_beard=False, surface_beard=False, stem='Best fit'):
    modes = ['surface-beard-only'] if surface_beard else ['hide-beard'] if hide_beard else []
    model = 'Zoth Head - Focused Fit' if stem == 'Focused fit' else 'Zoth Head - Director Fit'
    run_blender('apply', folder / stem, folder / model, folder / 'Fit input.json', *modes)


def write_json(path, data):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(data, indent=2), encoding='utf-8')
    temporary.replace(path)


def optimize(folder, marks, plan, start_from=START_FROM):
    from pymoo.algorithms.soo.nonconvex.de import DE
    from pymoo.core.problem import ElementwiseProblem

    vector = np.zeros(len(marks.names))
    if start_from:
        source = (FOLDER / start_from).resolve()
        saved = json.loads(source.read_text(encoding='utf-8'))['parameters']
        vector = np.array([saved.get(name, 0.) for name in marks.names])
        if not np.isfinite(vector).all() or (abs(vector) > 1).any():
            raise ValueError(f'Starting vector in {source} is outside the supported bounds.')
    initial_errors = marks.errors(vector)
    best = vector.copy()
    best_errors = initial_errors
    best_score = sum(best_errors)
    rng = np.random.default_rng(SEED)
    history = []
    started = monotonic()
    log = CandidateLog(folder, marks)

    def checkpoint(stage, generation, status):
        log.flush()
        write_json(folder / CHECKPOINT, {
            'status': status, 'stage': stage, 'generation': generation, 'seed': SEED,
            'initial_objective_px': sum(initial_errors), 'objective_px': best_score,
            'view_scores_px': dict(zip(marks.cameras, best_errors)),
            'parameters': dict(zip(marks.names, best)), 'evaluations': log.count,
            'history': history,
        })

    initial_landmarks, initial_contours = marks.components(vector)
    write_json(folder / 'Run plan.json', {
        'seed': SEED, 'start_from': str(start_from) if start_from else None,
                'objective': 'Equal sum across views of landmark mean plus weighted silhouette mean.',
        'contour_weight': CONTOUR_WEIGHT,
        'stages': [{'name': name, 'groups': groups, 'minutes': minutes, 'generations': limit,
                    'editable_parameters': [marks.names[i] for i in marks.editable(groups)]}
                   for name, groups, minutes, limit in plan],
    })
    stage = 'Initial'
    generation = 0
    checkpoint(stage, generation, 'running')
    try:
        for stage, groups, minutes, generation_limit in plan:
            indices = marks.editable(groups)
            stage_start = best.copy()
            stage_score = best_score
            count = max(32, 4 * len(indices))
            low, high = marks.bounds(indices, vector)
            population = rng.uniform(low, high, (count, len(indices)))
            population[:count//2] = np.clip(
                stage_start[indices] + rng.normal(0., .16, (count//2, len(indices))), low, high)
            population[0] = stage_start[indices]
            generation = 0
            stage_started = monotonic()
            deadline = stage_started + minutes*60 if minutes is not None else math.inf
            next_status = stage_started + STATUS_SECONDS

            class StageProblem(ElementwiseProblem):
                def _evaluate(self, values, out, *args, **kwargs):
                    nonlocal best, best_errors, best_score
                    candidate = stage_start.copy()
                    candidate[indices] = values
                    errors = marks.errors(candidate)
                    score = sum(errors)
                    improved = score < best_score
                    log.record(stage, generation, groups, monotonic()-started,
                               improved, errors, candidate)
                    if improved:
                        best, best_errors, best_score = candidate, errors, score
                    out['F'] = score

            problem = StageProblem(n_var=len(indices), n_obj=1, xl=low, xu=high)
            algorithm = DE(pop_size=count, sampling=population)
            algorithm.setup(problem, termination=('n_gen', generation_limit or 2_000_000_000),
                            seed=int(rng.integers(2**30)), verbose=False)
            print(f'\n{stage}: {len(indices)} editable parameters. Starting at {stage_score:.3f} px.',
                  flush=True)
            while algorithm.has_next() and (generation == 0 or monotonic() < deadline):
                generation += 1
                algorithm.next()
                checkpoint(stage, generation, 'running')
                if monotonic() >= next_status:
                    print(f'  Generation {generation:,}, {log.count:,} total evaluations, '
                          f'best {best_score:.3f} px.', flush=True)
                    next_status = monotonic() + STATUS_SECONDS

            history.append({'stage': stage, 'groups': groups, 'generations': generation,
                            'elapsed_seconds': round(monotonic()-stage_started, 2),
                            'before_px': stage_score, 'after_px': best_score})
            checkpoint(stage, generation, 'running')
            if stage == 'Cheeks and tusks':
                (folder/'Focused fit.json').write_bytes((folder/CHECKPOINT).read_bytes())
            print(f'  Finished {generation:,} generations. Best {best_score:.3f} px.', flush=True)
        checkpoint(stage, generation, 'complete')
    except KeyboardInterrupt:
        checkpoint(stage, generation, 'interrupted')
        raise
    finally:
        log.close()
    final_landmarks, final_contours = marks.components(best)
    with (folder/'Fit scores.csv').open('w', newline='', encoding='utf-8-sig') as stream:
        writer = csv.writer(stream)
        writer.writerow(['view','landmarks_before_px','landmarks_after_px',
                         'contours_before_px','contours_after_px',
                         'combined_before_px','combined_after_px'])
        writer.writerows(zip(marks.cameras, initial_landmarks, final_landmarks,
                             initial_contours, final_contours, initial_errors, best_errors))
    print(f'\nObjective: {sum(initial_errors):.3f} -> {best_score:.3f} px', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--quick', action='store_true', help='Run two generations per stage.')
    parser.add_argument('--no-render', action='store_true')
    parser.add_argument('--start-from', type=Path)
    parser.add_argument('--contour-trial', action='store_true',
                        help='Run two short local stages and a joint shape pass with cameras fixed.')
    parser.add_argument('--jaw-cheek-trial', action='store_true',
                        help='Fit jaw and cheeks with fixed cameras and without beard targets.')
    parser.add_argument('--surface-followup', action='store_true',
                        help='Fit cheeks and new tusk controls, then run the fixed-camera shape stages.')
    parser.add_argument('--render-checkpoint', type=Path, metavar='RUN_FOLDER')
    args = parser.parse_args()
    if args.render_checkpoint:
        render(args.render_checkpoint.resolve(), surface_beard=args.surface_followup)
        return
    plan = schedule(args.quick)
    if args.contour_trial:
        if args.start_from is None:
            parser.error('--contour-trial requires --start-from with a saved checkpoint.')
        plan = [('Ears', ('ears',), .28, None),
                ('Beard and jaw', ('beard','jaw'), .38, None),
                ('Joint contour', ('ears','beard','jaw'), .42, None)]
        if args.quick:
            plan = [(name, groups, None, 2) for name, groups, _, _ in plan]
    if args.jaw_cheek_trial:
        if args.start_from is None or args.contour_trial:
            parser.error('Use --jaw-cheek-trial with --start-from and without --contour-trial.')
        plan = [('Jaw', ('jaw',), .27, None),
                ('Cheeks', ('cheeks',), .25, None),
                ('Joint jaw and cheeks', ('jaw','cheeks'), .30, None)]
        if args.quick:
            plan = [(name, groups, None, 2) for name, groups, _, _ in plan]
    if args.surface_followup:
        if args.start_from is None or args.contour_trial or args.jaw_cheek_trial:
            parser.error('The surface follow-up needs --start-from and its own run.')
        focused = ('Cheeks and tusks', ('cheeks','tusks'), CHEEK_TUSK_MINUTES, CHEEK_TUSK_GENERATIONS)
        if args.quick:
            focused = (*focused[:2], None, 2)
        plan = [focused, *[stage for stage in plan if stage[1] != ('camera',)]]
    if CSV_ROWS_PER_FILE < 1 or SHAPE_CYCLES < 0:
        raise ValueError('CSV rows must be positive and shape cycles cannot be negative.')
    stamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    label = 'Quick ' if args.quick else 'Contour ' if args.contour_trial else 'Jaw cheeks ' if args.jaw_cheek_trial else 'Surface follow-up ' if args.surface_followup else ''
    folder = RUNS / f'{label}{stamp}_{uuid4().hex[:6]}'
    folder.mkdir(parents=True)
    print(f'Results folder: {folder}', flush=True)
    if RECOLLECT_LANDMARKS:
        run_blender('collect', folder / 'Fit input.json')
    else:
        (folder / 'Fit input.json').write_bytes((FOLDER / 'Fit input.json').read_bytes())
    marks = Marks(folder / 'Fit input.json', jaw_cheek_only=args.jaw_cheek_trial,
                  surface_beard=args.surface_followup)
    if args.contour_trial and not all(marks.contours.values()):
        raise ValueError('The contour trial needs outline traces for every fitted view.')
    optimize(folder, marks, plan, args.start_from.resolve() if args.start_from else START_FROM)
    if RENDER_AT_END and not args.no_render:
        if args.surface_followup:
            render(folder, surface_beard=True, stem='Focused fit')
        render(folder, hide_beard=args.jaw_cheek_trial, surface_beard=args.surface_followup)
    print(f'\nResults saved to {folder}', flush=True)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\nStopped. Any saved checkpoint and candidate logs are kept in the run folder.',
              file=sys.stderr)
        sys.exit(130)





