"""Independent reference for one 200 Hz window. Both cohorts use 30–40 Hz gamma."""
import numpy as np

FS = 200
PAIRS = ((0, 2), (0, 3), (0, 4), (1, 3), (1, 4), (2, 4))
ADJACENT = ((0, 1), (1, 2), (2, 3), (3, 4))
RATIOS = ((0, 2, 3), (0, 2, 4), (1, 3, 3), (1, 3, 4), (2, 4, 3), (2, 4, 4))


def _bands(x, top):
    side = len(x) // 2
    y = np.pad(x, side, mode="reflect", reflect_type="odd")
    hz = np.fft.fftfreq(len(y), 1 / FS)
    edges = (.5, 4, 8, 13, 30, top)
    spectrum = 2 * np.fft.fft(y)
    z, f = [], []
    for lo, hi in zip(edges, edges[1:]):
        band = spectrum * ((hz >= lo) & (hz < hi))
        signal = np.fft.ifft(band)[side:side + len(x)]
        weighted = np.fft.ifft(hz * band)[side:side + len(x)]
        freq = (signal.conj() * weighted).real / np.maximum(abs(signal)**2, 1e-20)
        z.append(signal)
        f.append(freq.clip(lo, hi))
    return np.array(z), np.array(f)


def _amplitude(amp, size):
    b = amp.reshape(5, -1, size)
    a = (b - b.mean(-1, keepdims=True)) / b.std(-1, keepdims=True).clip(min=1e-12)
    return a.reshape(amp.shape)


def _standardize(amp, unit, size):
    v = unit.reshape(5, -1, size)
    m = v.mean(-1, keepdims=True)
    u = (v - m) / np.sqrt(np.maximum(1 - abs(m)**2, .1))
    return _amplitude(amp, size), u.reshape(unit.shape)


def _parts(pac, aac):
    return np.concatenate([pac.real, pac.imag, aac], axis=-1)


def _means(series, size=FS):
    return np.stack(series).reshape(len(series), -1, size).mean(-1).T


def _pairs(a, u, fast, pairs=PAIRS, size=FS):
    pac = _means([u[i] * fast[j] for i, j in pairs], size)
    aac = _means([a[i] * fast[j] for i, j in pairs], size)
    return pac, aac


def _excess(slow, fast):
    # correlate conjugates its second argument. Duplicate fast for circular lags.
    r = np.correlate(np.r_[fast, fast[:-1]], slow.conj(), "valid") / len(fast)
    if np.iscomplexobj(slow):
        r = abs(r)
    null = r[FS:len(fast) - FS + 1]
    return (r[0] - null.mean()) / max(null.std(), 1e-6)


def _ppcpfc(unit, amp, freq, perm):
    ppc, pfc = [], []
    for i, j, k in RATIOS:
        x, y = unit[i]**k, unit[j, perm]
        scale = (1 - abs(x.mean())**2) * (1 - abs(y.mean())**2)
        ppc.append((x - x.mean()) * (y - y.mean()).conj() / np.sqrt(max(scale, 1e-12)))
    for i, j in PAIRS:
        x, w, f = unit[i], amp[j, perm]**2, freq[j, perm]
        w /= max(w.mean(), 1e-20)
        f = f - (w * f).mean()
        scale = (1 - abs((w * x).mean())**2) * (w * f**2).mean()
        pfc.append(x * w * f / np.sqrt(max(scale, 1e-20)))
    p, q = _means(ppc), _means(pfc)
    return np.column_stack([p.real, p.imag, q.real, q.imag])


def _ratio(values):
    out = values.copy()
    for group in (slice(0, 3), slice(3, 5), slice(5, 6)):
        total = abs(values[:, group]).sum(1, keepdims=True)
        out[:, group] /= np.maximum(total, 1e-3)
    return out


def _lead(x, top, perm):
    z, freq = _bands(x, top)
    amp = abs(z)
    unit = z / np.maximum(amp, 1e-20)
    a, u = _standardize(amp, unit, len(x))
    fast = a[:, perm]
    pac, aac = _pairs(a, u, fast)
    phase = _parts(pac, aac)
    mean = pac.mean(0)
    rotated = pac * mean.conj() / np.maximum(abs(mean), 1e-20)
    excess = [_excess(slow[i], fast[j]) for slow in (u, a) for i, j in PAIRS]
    whole = np.r_[abs(mean), mean.real, mean.imag, aac.mean(0), excess]
    window = np.tile(whole, (len(phase), 1))

    def local(size):
        a, u = _standardize(amp, unit, size)
        moved = _amplitude(amp[:, perm], size)
        return _parts(*_pairs(a, u, moved, size=size)).reshape(len(phase), -1)

    return dict(share=np.column_stack([rotated.real, aac]), phase=phase,
                excess=window[:, 24:], window=window,
                both=np.column_stack([phase, window[:, :6], window[:, 18:]]),
                ppcpfc=_ppcpfc(unit, amp, freq, perm), local1=local(FS), local025=local(FS // 4),
                ratio=_parts(_ratio(pac), _ratio(aac)), adjacent=_parts(*_pairs(a, u, fast, ADJACENT)))


def coupling(x, top=40, perm=None):
    """[lead, time] and optional [time] fast index -> [lead, second, feature] per arm."""
    index = slice(None) if perm is None else np.asarray(perm)
    leads = [_lead(row, top, index) for row in np.asarray(x, dtype=np.float64)]
    result = {key: np.stack([lead[key] for lead in leads]) for key in leads[0]}
    result["leadmean"] = np.broadcast_to(result["phase"].mean(0), result["phase"].shape)
    return {key: value.astype(np.float32) for key, value in result.items()}
