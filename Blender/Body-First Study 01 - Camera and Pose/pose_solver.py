"""Bounded least squares for the body-first pose study."""
import numpy as np


def solve(residual, initial, low, high, step, iterations):
    """Small bounded, damped least-squares fit using finite differences."""
    x = np.array(initial, dtype=float)
    f = residual(x)
    damping = 0.015
    costs = [float(f @ f)]
    for _ in range(iterations):
        columns = []
        for i, spacing in enumerate(step):
            trial = x.copy()
            direction = spacing if x[i] + spacing <= high[i] else -spacing
            trial[i] += direction
            columns.append((residual(trial) - f) / direction)
        jac = np.column_stack(columns)
        normal = jac.T @ jac
        gradient = jac.T @ f
        diag = np.diag(np.maximum(normal.diagonal(), 1e-6))
        improved = False
        for _ in range(8):
            delta = np.linalg.solve(normal + damping * diag, -gradient)
            trial = np.clip(x + delta, low, high)
            next_f = residual(trial)
            cost = float(next_f @ next_f)
            if cost < costs[-1] - 1e-8:
                x, f = trial, next_f
                costs.append(cost)
                damping = max(damping * 0.5, 1e-5)
                improved = True
                break
            damping *= 4
        if not improved:
            break
    return x, costs
