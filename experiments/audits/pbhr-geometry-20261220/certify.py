"""Validated local rank at fixed spectrum, PAC bins, patch means and activity.

Requires python-flint 0.8.0. All branch decisions use rigorous Arb enclosures.
This certifies a smooth branch of the real-arithmetic L2 equations. It is not
an estimate of the rank of any EEG dataset. See proof.md for the statements.
"""
import argparse
import json

from flint import acb, arb, arb_mat, ctx, fmpq


def check(condition, where):
    if not condition:
        raise ArithmeticError(f"uncertified: {where}")


def cis(numerator, denominator):
    s, c = arb.sin_cos_pi_fmpq(fmpq(2*numerator, denominator))
    return acb(c, s)


def modes(sec):
    """(DFT bin, numerator of amplitude in twentieths, phase in turns / 10007)."""
    base = [(11, 20), (17, 5), (27, 4), (36, 5), (51, 6), (157, 4)]
    fixed = [(i*sec//5, a, 437+11*i) for i, a in base]
    fast = [(j, 2, (17*j**3+31*j**2+53*j+97) % 10007) for j in range(13*sec, 30*sec)]
    return fixed, fast


def dot(a, b):
    return (a.conjugate()*b).real


def blocks(x):
    return [sum(x[i:i+50]) for i in range(0, len(x), 50)]


def unit(x):
    check(abs(x) > arb("1e-250"), "nonzero, outside normalization floor")
    return x / abs(x)


def unit_diff(z, u, dz):
    return (dz-u*dot(u, dz))/abs(z)


def classify(values):
    """Prove an activation mask. Sorted lower and upper endpoints bound the median."""
    a = [abs(z) for z in values]
    mid = len(a)//2
    lo = sorted(x.lower() for x in a)
    hi = sorted(x.upper() for x in a)
    lower = lo[mid-1]+lo[mid]
    upper = hi[mid-1]+hi[mid]
    check(all(x > upper or x < lower for x in a), "strict amplitude threshold")
    return [x > upper for x in a]


def positive(x):
    check(x > 0 or x < 0, "strict sign")
    return x if x > 0 else arb(0)


def winner(items, name):
    candidates = list(items)
    k = max(candidates, key=lambda i: float(items[i]))
    check(all(items[k] > items[j] for j in candidates if j != k), name)
    return k


def select_cycles(phase, amp):
    angle = [x.arg() for x in phase]
    pi = arb.pi()
    edge = []
    bins = [[] for _ in range(18)]
    for i, x in enumerate(angle):
        pos = (x+pi)*9/pi
        k = int(float(pos))
        check(0 <= k < 18 and pos > k and pos < k+1, "phase bin")
        bins[k].append(i)
        if i:
            v = x-angle[i-1]+pi
            check(not v.contains(0), "wrap")
            if v < 0:
                edge.append(i)
    check(all(bins), "all phase bins occupied")
    peaks = [winner({i: amp[i] for i in range(a, b)}, "cycle peak")
             for a, b in zip(edge, edge[1:])]
    check(len(peaks) >= 4, "enough cycles")
    return bins, peaks


def witness(sec, bits):
    ctx.prec = bits
    n, m = 200*sec, 4*sec
    times = range(n)
    fixed, fast = modes(sec)
    roots = [cis(k, n) for k in times]
    def vector(mode):
        k, amp20, phase = mode
        c = (arb(amp20)/20)*cis(phase, 10007)
        return [c*roots[k*i % n] for i in times]

    slow = [a+b for a, b in zip(vector(fixed[0]), vector(fixed[1]))]
    phase = list(map(unit, slow))
    # The 2–4 Hz envelope is in [0.75, 1.25]. Each of the next three bands is a single tone.
    # Only the final three narrow bands can pass the two-median gate.
    def band(low, high):
        terms = [vector(q) for q in fast+[fixed[-1]] if low*sec <= q[0] < high*sec]
        return list(map(sum, zip(*terms)))

    beta = band(13, 30)
    amp = list(map(abs, beta))
    check(min(x.lower() for x in amp) > arb("1e-250"), "nonzero beta envelope")
    bins, peaks = select_cycles(phase, amp)
    avg = sum(amp)/n
    u = [(a-avg)*v for a, v in zip(amp, phase)]
    z = blocks(u)
    total = sum(z)
    ref = unit(total)
    proj = [dot(ref, x) for x in u]
    weight = list(map(positive, proj))
    w = list(map(positive, blocks(proj)))
    mass = sum(weight)
    w1, w2 = sum(w), sum(x*x for x in w)
    check(mass > 0 and w2 > 0, "positive mass")
    p = w1*w1/w2
    indices = [(13, 19), (19, 28), (28, 45)]
    banks = [band(*ab) for ab in indices]
    flags = list(map(classify, banks))
    active = [[b for b in range(3) if flags[b][i]] for i in times]
    count = [len(g) for g in active]
    units = [{b: unit(banks[b][i]) for b in g} for i, g in enumerate(active)]
    alignment = [sum(q.values(), acb(0)) for q in units]
    alignment_len = list(map(abs, alignment))
    for i in times:
        if active[i]:
            check(alignment_len[i] > 0, "alignment length")
    bval = sum(weight[i]*alignment_len[i] for i in times)/mass
    aval = sum(weight[i]*count[i] for i in times)/mass
    carrier = {i: unit(beta[i]) for i in peaks}
    resultant = sum(carrier.values())
    h = abs(resultant)/len(peaks)
    direction = unit(resultant)
    energy = sum(dot(t, t) for t in z)
    check(energy > 0, "lag denominator")
    lags = range(2, 9)
    check(energy > arb("1e-250"), "nondegenerate energy")
    raw = {l: sum(dot(z[i], z[i+l]) for i in range(m-l))/energy for l in lags}
    top = winner(raw, "strict peak lag")
    ratio = dot(total, total)/energy
    alpha = {l: arb(m-l)/(m*(m-1)) for l in lags}
    centered = [raw[l] - alpha[l]*(ratio-1) for l in lags]

    def column(mode):
        # Differentiate one beta Fourier phase with respect to radians.
        dzeta = [acb(-x.imag, x.real) for x in vector(mode)]
        band_index = next(j for j, (a, b) in enumerate(indices) if a*sec <= mode[0] < b*sec)
        da = [dot(beta[i], dzeta[i])/amp[i] for i in times]
        davg = sum(da)/n
        du = [phase[i]*(da[i]-davg) for i in times]
        dz = blocks(du)
        dt = sum(dz)
        dref = unit_diff(total, ref, dt)
        dq = [dot(ref, du[i])+dot(dref, u[i]) for i in times]
        dweight = [dq[i] if weight[i] > 0 else arb(0) for i in times]
        dw = [d if v > 0 else arb(0) for v, d in zip(w, blocks(dq))]
        dp = 2*(w1*sum(dw)-p*sum(x*y for x, y in zip(w, dw)))/w2
        db = sum(dweight[i]*(alignment_len[i]-bval) for i in times)
        for i in times:
            if band_index in units[i] and count[i] > 1:
                dhat = unit_diff(banks[band_index][i], units[i][band_index], dzeta[i])
                db += weight[i]*dot(alignment[i], dhat)/alignment_len[i]
        db /= mass
        dactive = sum(dweight[i]*(count[i]-aval) for i in times)/mass
        ds = sum(unit_diff(beta[i], carrier[i], dzeta[i]) for i in peaks)
        dh = dot(direction, ds)/len(peaks)
        de = 2*sum(dot(z[i], dz[i]) for i in range(m))
        dratio = (2*dot(total, dt)-ratio*de)/energy
        dr = {}
        for l in lags:
            dc = sum(dot(dz[i], z[i+l])+dot(z[i], dz[i+l]) for i in range(m-l))
            dr[l] = (dc-raw[l]*de)/energy
        dc = [dr[l]-alpha[l]*dratio for l in lags]
        # The last beta patch mean follows from all bin means and earlier patches.
        return ([sum(da[i] for i in group)/len(group) for group in bins] +
                [x/50 for x in blocks(da)[:-1]] + [dactive, dp, db, dh, dr[top]] + dc)

    size = 18+(m-1)+1+4+7
    selected = [fast[i*len(fast)//size] for i in range(size)]
    matrix = arb_mat([column(q) for q in selected]).transpose()
    check(matrix.nrows() == matrix.ncols() == size, "Jacobian shape")
    det = matrix.det()
    check(det.is_finite() and not det.contains(0), "Jacobian nonsingular")
    return dict(seconds=sec, bits=bits, dimension=size, derivative_unit="radian",
                cycles=len(peaks), peak_lag=top, positive_patches=sum(v > 0 for v in w),
                coactive_samples=sum(k >= 2 for k in count),
                values={k: v.str(14) for k, v in zip(
                    ["active", "P", "B", "H", "R"]+[f"lag{i}" for i in lags],
                    [aval, p, bval, h, raw[top]]+centered)},
                det=det.str(20), excludes_zero=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--bits", type=int, default=256)
    parser.add_argument("--seconds", type=int, nargs="+", choices=(5, 10), default=[5, 10])
    args = parser.parse_args()
    print(json.dumps([witness(t, args.bits) for t in args.seconds], indent=2))
