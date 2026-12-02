"""The 5 s window control changes only the length over which the local PAC moment is averaged."""
import torch
import yaml

from paclock_bench.models.build import build_model


def configs():
    return [yaml.safe_load(open(f'configs/model/{n}.yaml')) for n in ('tuev-scratch', 'tuev-pac5s')]


def test_config_differs_only_in_pac_patch_len():
    short, full = configs()
    skip = {'name', 'group', 'reproduction', 'model_kwargs'}
    assert {k: v for k, v in short.items() if k not in skip} == {k: v for k, v in full.items() if k not in skip}
    a, b = dict(short['model_kwargs']), dict(full['model_kwargs'])
    assert (a.pop('pac_patch_len'), b.pop('pac_patch_len')) == (50, 1000) and a == b


def test_same_initialization_different_tokens_and_finite_gradients():
    torch.set_num_threads(2)
    short, full = configs()
    torch.manual_seed(0); a = build_model(short, (16, 1000)).eval()
    torch.manual_seed(0); b = build_model(full, (16, 1000)).eval()
    sa, sb = a.state_dict(), b.state_dict()
    assert sa.keys() == sb.keys() and all(torch.equal(sa[k], sb[k]) for k in sa)
    assert sum(p.numel() for p in b.parameters()) == 1_224_486
    x = torch.randn(2, 16, 1000, generator=torch.Generator().manual_seed(0))
    ya, yb = a(x), b(x)
    assert ya.shape == yb.shape and float((ya - yb).detach().abs().max()) > 1e-6
    yb.square().sum().backward()
    assert all(torch.isfinite(p.grad).all() for p in b.parameters() if p.grad is not None)


def test_chbmit_5s_window_runs_on_10s_records_with_the_control_parameters():
    torch.set_num_threads(2)
    full = yaml.safe_load(open('configs/model/chbmit-pac5s.yaml'))
    short = dict(full, model_kwargs=dict(full['model_kwargs'], pac_patch_len=50))
    assert full['model_kwargs']['pac_patch_len'] == 1000
    torch.manual_seed(0); a = build_model(short, (16, 2000)).eval()
    torch.manual_seed(0); b = build_model(full, (16, 2000)).eval()
    sa, sb = a.state_dict(), b.state_dict()
    assert sa.keys() == sb.keys() and all(torch.equal(sa[k], sb[k]) for k in sa)
    with torch.no_grad():
        y = b(torch.randn(2, 16, 2000, generator=torch.Generator().manual_seed(0)))
    assert torch.isfinite(y).all()
