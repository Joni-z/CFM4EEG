"""Frozen, lead-level PAC readout. The classifier never sees these targets."""
import numpy as np
import torch

import rotation as rot

B = 26  # intercept and 25 single-band features
D = rot.WIDTH
E = 6
RIDGE = 1e-3


def solve(gram):
    """Residualize PAC and tokens against unpenalized singles. Ridge only the standardized token residuals."""
    # gram = [1, single, tokens, PAC]' [1, single, tokens, PAC] / n, per model
    g = gram[:, :B, :B]
    projection = np.linalg.pinv(g, hermitian=True, rcond=1e-10) @ gram[:, :B, B:]
    residual = gram[:, B:, B:] - gram[:, B:, :B] @ projection
    xx, xy = residual[:, :D, :D], residual[:, :D, D:]
    scale = np.maximum(np.diagonal(xx, axis1=-2, axis2=-1), 1e-12)
    w = np.linalg.solve(xx + RIDGE * np.eye(D) * scale[:, None], xy)
    base = projection[:, :, D:]
    return base[0], np.concatenate((base - projection[:, :, :D] @ w, w), 1)


@torch.no_grad()
def batches(model, data, rows):
    model.eval()
    for r in rows.split(256):
        at = r[None].expand(model.S, -1)
        x = data.get("base", r)[None].expand(model.S, -1, -1, -1, -1)
        inputs = rot.inputs(data, at)
        h = model(x, inputs, tokens=True).float().mean(-2).reshape(model.A * model.S, -1, D)
        c = inputs[0][0, 0, :, :, 0, :B - 1].reshape(-1, B - 1).float()
        s = torch.cat((torch.ones_like(c[:, :1]), c), -1)
        y = data.pac[r.to(data.home)].reshape(-1, E)
        yield s.cpu().numpy(), h.cpu().numpy(), y.cpu().numpy()


def coefficients(model, data, take):
    gram = np.zeros((model.A * model.S, B + D + E, B + D + E), np.float64)
    for s, h, y in batches(model, data, take):
        for g, tokens in zip(gram, h):
            features = np.concatenate((s, tokens, y), 1).astype(np.float64)
            g += features.T @ features
    return solve(gram / gram[:, :1, :1])


def predictions(model, data, rows, coef):
    """[1 + arms * seeds, window, lead, pair]; first row is the single-only prediction."""
    base, weights = coef
    result = np.empty((1 + len(weights), len(rows), data.pac.shape[1], E), np.float32)
    i = 0
    for s, h, _ in batches(model, data, rows):
        n = len(s) // result.shape[2]
        result[0, i:i+n] = (s @ base).reshape(n, -1, E)
        result[1:, i:i+n] = (s @ weights[:, :B] + h @ weights[:, B:]).reshape(len(weights), n, -1, E)
        i += n
    return result


def errors(pred, target):
    """Sum over leads, keeping windows for paired patient resampling."""
    out = np.empty((len(pred), len(target), E), np.float64)
    for i, p in enumerate(pred):
        out[i] = np.square(p.astype(np.float64) - target).sum(1)
    return out


def measure(errors, groups, draws):
    """R2 relative to the single-only predictor, averaged over six pairs. Bootstrap fixed predictions."""
    grouped = np.zeros((draws.shape[1], len(errors), E), np.float64)
    np.add.at(grouped, groups, errors.transpose(1, 0, 2))
    sums = grouped.sum(0)
    samples = (draws @ grouped.reshape(len(grouped), -1)).reshape(len(draws), len(errors), E)
    if not (np.all(sums[0] > 0) and np.all(samples[:, 0] > 0)):
        raise ValueError("Degenerate conditional PAC denominator")
    point = 1 - sums[1:] / sums[:1]
    boot = 1 - samples[:, 1:] / samples[:, :1]
    return point.mean(-1).reshape(3, 3), boot.mean(-1).T.reshape(3, 3, -1), point.reshape(3, 3, E)
