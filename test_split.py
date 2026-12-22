import numpy as np

from split import SPLITS, Marbles

rng = np.random.default_rng(1)
picture = rng.random((32, 32, 3))
m = Marbles(picture)


def test_doubles_on_every_landing():
    for k in range(SPLITS + 1):
        t = m.first_landing + (k - 0.5) * m.period if k else 0
        assert len(m.at(t)[0]) == 2 ** k


def test_picture_is_reproduced():
    colour = m.at(m.reveal)[2]
    assert np.allclose(colour.reshape(32, 32, 3), picture)


def test_children_start_at_their_parent_and_keep_its_colour():
    for k in range(1, SPLITS + 1):
        axis = 1 if k % 2 else 0
        xy, colour = m.generations[k]
        shape = list(m.generations[k - 1][0].shape)
        shape.insert(axis + 1, 2)
        assert np.allclose(xy.reshape(shape).mean(axis + 1), m.generations[k - 1][0])
        shape[-1] = 3
        assert np.allclose(colour.reshape(shape).mean(axis + 1), m.generations[k - 1][1])


def test_nothing_sinks_below_the_board_and_the_loop_closes():
    for t in np.linspace(0, m.duration, 400, endpoint=False):
        pos, r, _ = m.at(t)
        assert (pos[:, 2] >= r - 1e-9).all()
    a, b = m.at(0), m.at(m.duration - 1e-6)
    assert np.allclose(a[0], b[0], atol=1e-3)
