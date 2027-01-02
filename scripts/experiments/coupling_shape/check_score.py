"""Synthetic reference checks against row-level Cohen kappa and explicit weighted mean loss."""
import numpy as np
from sklearn.metrics import cohen_kappa_score

from probe import ARMS
from score import score_draws, comparisons


def main():
    rng = np.random.default_rng(43)
    group = np.repeat(np.arange(25), rng.integers(30, 80, 25))
    y = rng.integers(0, 6, len(group))
    pred = np.where(rng.random(len(group)) > .42, y, rng.integers(0, 6, len(group)))
    losses = rng.uniform(0, 1000, (2, len(y)))
    draws = np.vstack((np.ones(25), rng.multinomial(25, np.full(25, 1/25), 15)))
    obs = score_draws(y, group, pred, losses, draws, (2, 3))
    for i, draw in enumerate(draws):
        take = np.repeat(np.arange(len(group)), draw[group].astype(int))
        gold, guess = y[take], pred[take]
        ref = np.stack([losses[:, take[gold==j]].mean(1) for j in range(6)])
        np.testing.assert_allclose(obs[i, 0], [*(-ref.mean(0)), cohen_kappa_score(gold, guess)], atol=1.e-11)
        for j in (2, 3):
            np.testing.assert_allclose(obs[i, j-1], [*(-ref[j]), cohen_kappa_score(gold==j, guess==j)], atol=1.e-11)
    fake = {k:np.zeros((16, 3)) for k in ARMS}
    fake["W/PAC"][:, 0] = 20.
    fake["WSp/PAC"][:, 0] = 25.
    fake["WS/PAC"][:, 0] = 16.
    fake["WS/off"][:, 0] = 6.
    fake["WS/PAC_perm"][:, 0] = 5.
    a = comparisons(fake)
    p = a["relations"]["PAC"]
    assert p["specific"]["WS"]["mbit"]["point"] == 11.
    assert p["drop_W"]["mbit"]["point"] == 9.
    assert p["drop_WSp"]["mbit"]["point"] == 14.
    assert p["fraction_of_W_mbit"]["W_to_WS"]["lo"] == .45
    assert p["fraction_of_W_mbit"]["WSp_to_WS"]["hi"] == .70
    assert p["S_on_W_plus_real"]["mbit"]["point"] == -4.
    assert p["S_gain_reduction"]["mbit"]["point"] == 10.
    assert a["relations"]["AAC"]["fraction_of_W_mbit"] is None
    assert not p["practical_WS"]
    print("Paired draw statistics, signs, reverse comparisons and fraction gate passed.")


if __name__ == "__main__":
    main()
