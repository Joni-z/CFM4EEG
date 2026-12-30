"""CfFT training over accepted arrays.

Baseline reproduction uses scripts/rebuild/ and the original authors' trainers.
This trainer records validation selection, stopping reason, test metrics and
checkpoints under the requested output root.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import random
import time

import numpy as np
import torch
import yaml
from torch.utils.data import DataLoader

from ..data.datasets import build_dataloaders
from ..models.build import build_model, count_params
from .run_control import RunControl
from .losses import build_loss
from .metrics import compute_metrics, epoch0_peak_check, primary_metric
from .recipe_runtime import make_schedule, normalize_gradients, provenance
from .run_control import atomic_json


def cpu_state_dict(model: torch.nn.Module) -> dict:
    """Copy parameters and non-tensor extra state without retaining live aliases."""
    return {name: value.detach().cpu().clone() if isinstance(value, torch.Tensor)
            else copy.deepcopy(value) for name, value in model.state_dict().items()}


def set_seed(seed: int) -> None:
    """Seed every RNG that can affect a run.

    ``random`` is seeded too: the reference repo found that Python's module-level
    RNG drove per-batch augmentation choice and was the main source of
    run-to-run variance, because torch/numpy seeding does not touch it.
    """
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False



def _flatten_seq(logits, y):
    """Collapse a per-epoch sequence prediction to flat (N, K) / (N,).

    CBraMod's ISRUC model (model_for_isruc.py) classifies every epoch in a
    20-epoch sequence, so it returns (B, seq, K) against (B, seq) labels. Every
    other model returns (B, K). Flattening here keeps the loss, the metrics and
    the seed-averaging identical for both, and each epoch stays one prediction,
    which is what the corpus's kappa is defined over.
    """
    if logits.dim() == 3:
        logits = logits.reshape(-1, logits.shape[-1])
        y = y.reshape(-1)
    return logits, y


def amp_context(cfg: dict, device):
    """bf16 autocast when the config asks for it, else a no-op.

    bf16 rather than fp16: no loss scaling needed, and the dynamic range matters
    here because the frontend produces analytic-signal amplitudes that span
    several orders of magnitude across bands.

    The frontend is NOT covered by this. ``analytic.py`` already forces fp32 for
    the Hilbert transform, and the sinc filterbank and the phase estimate it
    feeds are the model's central quantity -- a gauge-invariant phase built from
    a bf16 arctangent is not the model. Autocast wraps the whole forward, but
    torch keeps the explicitly-cast fp32 regions in fp32, so the split is the
    existing one.
    """
    import contextlib
    if not cfg.get("amp"):
        return contextlib.nullcontext()
    dev = "cuda" if str(device).startswith("cuda") else "cpu"
    return torch.autocast(device_type=dev, dtype=torch.bfloat16)


def batch_to_device(batch, device, cfg=None):
    """Prepare identity-based cuts before device transfer and augmentation."""
    x, y, *features = batch
    kwargs = {"prior": features[0].to(device, non_blocking=True)} if features else {}
    if cfg and cfg.get("model_kwargs", {}).get("couplet") == "perm":
        from ..models.couplet import permutation_indices
        kwargs["couplet_index"] = permutation_indices(x).to(device, non_blocking=True)
    return x.to(device, non_blocking=True), y.to(device, non_blocking=True).long(), kwargs


def separate_couplet(model):
    """The Couplet branch when it is trained apart from its host, else None."""
    branch = getattr(model, "couplet", None)
    return branch if branch is not None and branch.separate else None


def host_loss(model, criterion, y):
    """The host's own loss, exactly as if the branch were absent. Zero by default."""
    branch = separate_couplet(model)
    if branch is None:
        return 0.
    logits, branch.host_logits = branch.host_logits.float(), None
    return criterion(logits.reshape(-1, logits.shape[-1]), y)


def clip_gradients(model, limit):
    """One global norm by default. A separate branch must not rescale its host's gradient."""
    branch = separate_couplet(model)
    if branch is None:
        torch.nn.utils.clip_grad_norm_(model.parameters(), limit)
        return
    torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p is not branch.weight], limit)
    torch.nn.utils.clip_grad_norm_([branch.weight], limit)


@torch.no_grad()
def evaluate(model, loader: DataLoader, device, criterion, num_classes: int,
             cfg: dict | None = None, return_raw: bool = False):
    model.eval()
    cfg = cfg or {}
    losses, logits_all, y_all = [], [], []
    for batch in loader:
        X, y, prior = batch_to_device(batch, device, cfg)
        with amp_context(cfg, device):
            logits = model(X, **prior)
        logits, y = _flatten_seq(logits, y)
        losses.append(criterion(logits.float(), y).item())
        logits_all.append(logits.float().cpu().numpy())
        y_all.append(y.cpu().numpy())
    logits_all = np.concatenate(logits_all)
    y_all = np.concatenate(y_all)
    m = compute_metrics(y_all, logits_all, num_classes)
    if return_raw:
        return float(np.mean(losses)), m, logits_all, y_all
    return float(np.mean(losses)), m


def build_optimizer(model, cfg):
    # Group A calibrates against published numbers, so it must train the way
    # those numbers were trained: BIOT uses plain Adam. AdamW decouples weight
    # decay, which at wd=1e-5 is a small but real difference in the objective.
    opt_name = cfg.get("optimizer", "adamw").lower()
    opt_cls = {"adam": torch.optim.Adam, "adamw": torch.optim.AdamW}[opt_name]
    opt_kwargs = {}
    if "optimizer_betas" in cfg:
        opt_kwargs["betas"] = tuple(cfg["optimizer_betas"])
    if "optimizer_eps" in cfg:
        opt_kwargs["eps"] = float(cfg["optimizer_eps"])
    lr = cfg.get("lr", 1e-4)
    wd = cfg.get("weight_decay", 1e-5)
    if cfg.get("layer_decay"):
        # LaBraM scales the LR by depth (--layer_decay 0.65). Without it the
        # pretrained blocks train at the head's rate and the recipe is not
        # LaBraM's any more.
        from .param_groups import layer_decay_param_groups, paclock_layer_decay_param_groups

        if hasattr(model, "encoder") and hasattr(model.encoder, "blocks"):
            groups = paclock_layer_decay_param_groups(model, lr, wd, cfg["layer_decay"])
        else:
            groups = layer_decay_param_groups(model, lr, wd, cfg["layer_decay"])
        optimizer = opt_cls(groups, **opt_kwargs)
        lrs = sorted({round(g["lr"], 8) for g in groups})
        print(f"  layer_decay={cfg['layer_decay']}: {len(groups)} groups, "
              f"lr {lrs[0]:.2e} .. {lrs[-1]:.2e}", flush=True)
    elif cfg.get("multi_lr") and hasattr(model, "backbone_parameters"):
        # CBraMod's finetune_trainer.py gives the pretrained backbone the
        # configured lr and the fresh head a batch-scaled one:
        #   {'params': other_params, 'lr': 0.001*(batch_size/256)**0.5}
        head_lr = 0.001 * (cfg.get("batch_size", 64) / 256) ** 0.5
        optimizer = opt_cls(
            [{"params": list(model.backbone_parameters()), "lr": lr},
             {"params": list(model.head_parameters()), "lr": head_lr}],
            weight_decay=wd,
            **opt_kwargs,
        )
        print(f"  multi_lr: backbone={lr:g} head={head_lr:g}", flush=True)
    else:
        optimizer = opt_cls((p for p in model.parameters() if p.requires_grad),
                            lr=lr, weight_decay=wd, **opt_kwargs)
    if getattr(model, "couplet", None) is not None:
        count = sum(p is model.couplet.weight for g in optimizer.param_groups for p in g["params"])
        if count != 1:
            raise ValueError(f"Expected one Couplet weight in the optimizer, found {count}")
    return optimizer


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--out", default="runs")
    ap.add_argument("--smoke-steps", type=int, default=0,
                    help="Train a few batches and validate two batches, without testing")
    args = ap.parse_args()

    cfg = yaml.safe_load(open(args.config))
    if cfg.get("disabled_reason"):
        raise ValueError("Disabled experiment: " + str(cfg["disabled_reason"]))
    if args.seed is not None:
        cfg["seed"] = args.seed
    seed = cfg.get("seed", 0)
    set_seed(seed)

    device = cfg.get("device", "cuda" if torch.cuda.is_available() else "cpu")
    dataset = cfg["dataset"]
    key = primary_metric(dataset)
    # Selection and reporting metrics may differ. CfFT defaults to the task's
    # primary metric. Native baseline selection belongs to the author trainer.
    # Class counts come from the executed manifest, not a historical constant.
    select_key = cfg.get("select_metric", key)

    # Explicit loaders retain their declared input normalization.
    if cfg.get("loader") == "biot":
        from ..data.biot_dataset import build_biot_dataloaders
        train_loader, val_loader, test_loader, info = build_biot_dataloaders(cfg)
    elif cfg.get("loader") == "tfm":
        # TFM normalises with q95 in its Dataset, same as BIOT
        from ..data.biot_dataset import build_biot_dataloaders
        train_loader, val_loader, test_loader, info = build_biot_dataloaders(cfg)
    elif cfg.get("loader") == "labram":
        from ..data.labram_dataset import build_labram_dataloaders
        train_loader, val_loader, test_loader, info = build_labram_dataloaders(cfg)
    else:
        train_loader, val_loader, test_loader, info = build_dataloaders(
            cfg, include_test=not bool(args.smoke_steps) and cfg.get("evaluate_test", True))
    # Checkpoint selection needs a *dense* validation curve -- hard rule 3 asks
    # whether the peak sits at the first evaluation, which is unanswerable when
    # one epoch is thousands of steps and only one point is recorded. But TUSZ's
    # dev split is 156,395 windows, so validating every 100 steps costs three
    # times what training does, and the run cannot finish.
    #
    # So mid-training selection may use a fixed subset of val. It is fixed
    # (seed 0, not the run's seed) so every seed and every model selects against
    # exactly the same windows, and the reported metrics still come from the
    # full test split -- only the checkpoint-picking signal is subsampled.
    val_cap = int(cfg.get("val_subsample", 0))
    if val_cap and len(val_loader.dataset) > val_cap:
        from torch.utils.data import Subset                      # noqa: PLC0415

        g = np.random.default_rng(0)
        idx = np.sort(g.choice(len(val_loader.dataset), val_cap, replace=False))
        val_loader = DataLoader(
            Subset(val_loader.dataset, idx.tolist()),
            batch_size=val_loader.batch_size, shuffle=False,
            num_workers=cfg.get("num_workers", 16), pin_memory=True)
        print(f"  val subsampled {len(idx)} / {len(val_loader.dataset) if False else val_cap} "
              f"windows for checkpoint selection (test split untouched)", flush=True)

    if "prior_dim" in info:
        if cfg.get("model_kwargs", {}).get("prior_injection") not in ("early", "late"):
            raise ValueError("prior_features requires early or late prior_injection")
        cfg["model_kwargs"]["prior_dim"] = info["prior_dim"]
    model = build_model(cfg, info["input_shape"]).to(device)
    if cfg.get("freeze_backbone"):
        # Linear-probe protocol: the (pretrained or control) backbone stays
        # fixed and only the fresh corpus-specific parts train -- head,
        # spatial_pe, montage where configured. The freeze set is exactly the
        # checkpoint-transferable set (_BACKBONE_PREFIXES), so a probe on a
        # random-init model freezes the same tensors and the three-way
        # comparison (v2 / v1 / random) moves a single variable.
        n_frozen = 0
        for pname, prm in model.named_parameters():
            if pname.startswith(("frontend.", "band_pe.", "encoder.")):
                prm.requires_grad_(False)
                n_frozen += 1
        print(f"  freeze_backbone: {n_frozen} tensors frozen; "
              f"training head/spatial_pe only", flush=True)
    if cfg.get("init_checkpoint"):
        # Add-on training (off by default): start from a trained reference;
        # only the declared new parameters may be absent from it.
        from ..paths import expand
        from .addon import load_init_checkpoint
        report = load_init_checkpoint(model, expand(cfg["init_checkpoint"]),
                                      cfg.get("init_new_parameters", ()))
        print(f"  init_checkpoint: {report['loaded']} tensors loaded and verified; "
              f"new: {report['new']}", flush=True)
    if cfg.get("trainable_parameters"):
        from .addon import freeze_except
        trainable_names = freeze_except(model, cfg["trainable_parameters"])
        print(f"  trainable_parameters: {trainable_names}; all other tensors frozen", flush=True)
    if cfg.get("compile"):
        # The tri-axial block is a chain of permute/reshape/LayerNorm around three
        # short attentions, so most of its kernels move memory rather than do
        # arithmetic. Those are exactly what inductor fuses. Opt-in: compilation
        # costs a minute of warm-up and ROCm support is newer than CUDA's, so a
        # run that does not ask for it is untouched.
        model = torch.compile(model)
    criterion = build_loss(cfg)
    n_params = count_params(model)

    out_dir = os.path.join(args.out, cfg["name"], f"seed{seed}")
    if os.path.exists(os.path.join(out_dir, "result.json")) or os.path.exists(os.path.join(out_dir, "best.pt")):
        raise FileExistsError(f"Existing run in {out_dir}; refusing to overwrite")
    os.makedirs(out_dir, exist_ok=True)
    atomic_json(os.path.join(out_dir, "provenance.json"), provenance(args.config, cfg, info))

    print(f"[{cfg['name']}] seed={seed} {n_params:.2f}M params on {device}", flush=True)
    print(f"  input {info['input_shape']} | samples {info['n_samples']}", flush=True)
    print(f"  primary metric: {key} | loss: {cfg['loss']}", flush=True)

    optimizer = build_optimizer(model, cfg)
    if cfg.get("model_kwargs", {}).get("couplet") is not None:
        model.couplet.fit(train_loader.dataset, train_loader.batch_size)
        model.couplet.separate = bool(cfg.get("couplet_separate", False))
        print(f"  Couplet statistics fixed on {model.couplet.train_windows.item()} training windows", flush=True)
    epochs = cfg.get("epochs", 20)
    scheduler = make_schedule(optimizer, cfg, len(train_loader))
    # Persist the effective parameter grouping, rather than just requested YAML.
    param_names = {id(p): n for n, p in model.named_parameters()}
    atomic_json(os.path.join(out_dir, "optimizer_groups.json"), [
        {**{k: v for k, v in g.items() if k != "params"},
         "parameters": [param_names[id(p)] for p in g["params"]]}
        for g in optimizer.param_groups])

    if args.smoke_steps:
        import itertools
        model.train()
        trainable = [p for p in model.parameters() if p.requires_grad]
        smoke = {"config": cfg, "seed": seed, "n_params_M": n_params,
                 "train_steps": [], "test_evaluated": False}
        if str(device).startswith("cuda"):
            torch.cuda.reset_peak_memory_stats()
        loop_started = time.monotonic()
        for step, batch in enumerate(itertools.islice(train_loader, args.smoke_steps)):
            started = time.monotonic()
            optimizer.zero_grad(set_to_none=True)
            X, y, prior = batch_to_device(batch, device, cfg)
            with amp_context(cfg, device):
                pred = model(X, **prior)
            pred, y = _flatten_seq(pred.float(), y)
            loss = criterion(pred, y) + host_loss(model, criterion, y)
            if cfg.get("source_aux_weight"):
                loss = loss + cfg["source_aux_weight"] * model.source_aux_loss(y)
            if not torch.isfinite(loss):
                raise FloatingPointError("Nonfinite smoke loss")
            loss.backward()
            grads = [p.grad for p in trainable if p.grad is not None]
            if not grads or not all(torch.isfinite(g).all() for g in grads):
                raise FloatingPointError("Missing or nonfinite smoke gradients")
            if not any(torch.count_nonzero(g).item() for g in grads):
                raise FloatingPointError("All smoke gradients are zero")
            if cfg.get("grad_clip"):
                clip_gradients(model, cfg["grad_clip"])
            optimizer.step()
            if scheduler is not None:
                scheduler.step()
            if str(device).startswith("cuda"):
                torch.cuda.synchronize()
            smoke["train_steps"].append({"step": step, "loss": loss.item(),
                                        "seconds": time.monotonic()-started})
        smoke["train_wall_seconds"] = time.monotonic() - loop_started
        if str(device).startswith("cuda"):
            smoke["peak_allocated_bytes"] = torch.cuda.max_memory_allocated()
            smoke["peak_reserved_bytes"] = torch.cuda.max_memory_reserved()
            smoke["gpu"] = torch.cuda.get_device_name()
        model.eval()
        vx, vy, vprior = batch_to_device(next(iter(val_loader)), device, cfg)
        if str(device).startswith("cuda"):
            torch.cuda.synchronize()
        val_started = time.monotonic()
        with torch.no_grad(), amp_context(cfg, device):
            reference_logits = model(vx, **vprior).float()
        if str(device).startswith("cuda"):
            torch.cuda.synchronize()
        smoke["validation_forward_seconds"] = time.monotonic() - val_started
        vp, vy = _flatten_seq(reference_logits, vy)
        vloss = criterion(vp, vy)
        if not torch.isfinite(vloss):
            raise FloatingPointError("Nonfinite validation smoke loss")
        # Exercise the actual checkpoint serialization and strict restoration.
        smoke_checkpoint = os.path.join(out_dir, "smoke.pt")
        torch.save({"model": cpu_state_dict(model),
                    "config": cfg, "purpose": "smoke only; not a trained result"}, smoke_checkpoint)
        # Release optimizer state and training model GPU memory before reload.
        del optimizer, scheduler, grads, trainable, pred, loss
        for parameter in model.parameters():
            parameter.grad = None
        model.cpu()
        if str(device).startswith("cuda"):
            torch.cuda.empty_cache()
        restored = build_model(cfg, info["input_shape"]).to(device)
        restored.load_state_dict(torch.load(smoke_checkpoint, map_location="cpu",
                                           weights_only=False)["model"], strict=True)
        restored.eval()
        with torch.no_grad(), amp_context(cfg, device):
            restored_logits = restored(vx, **vprior).float()
        torch.testing.assert_close(restored_logits, reference_logits, rtol=1e-5, atol=1e-6)
        smoke.update(validation_loss=vloss.item(), checkpoint_reload="passed",
                     status="passed", full_test_not_used=True)
        smoke["provenance"] = provenance(args.config, cfg, info)
        atomic_json(os.path.join(out_dir, "smoke.json"), smoke)
        print("SMOKE PASS (validation subset only, no test evaluation)", flush=True)
        return

    # Mid-epoch validation: on the large corpora one epoch is thousands of steps
    # and models peak inside epoch 0-1, so validating once per epoch samples the
    # curve too coarsely for best-checkpoint selection to land near the optimum.
    eval_every_steps = cfg.get("eval_every_steps", 0)

    best, best_state, val_curve = -np.inf, None, []
    best_val_metrics, best_val_tag, best_val_index = None, None, None
    best_threshold = .5
    last_threshold, last_val_metrics, last_val_tag = .5, None, None
    last_val_logits = None
    # Opt-in: keep every training-step score, so that a branch trained apart from this
    # host (couplet_separate) can be fitted afterwards exactly as if trained alongside.
    log_scores = bool(cfg.get("log_host_scores", False))
    if log_scores and (cfg.get("model_kwargs", {}).get("couplet") or int(cfg.get("accum_steps", 1)) != 1):
        raise ValueError("Host scores are logged for a coupling-free model with one step per batch")
    if log_scores:
        from ..models.couplet import window_keys
    checkpoint_selection = cfg.get("checkpoint_selection", "validation_best")
    if checkpoint_selection not in ("validation_best", "terminal"):
        raise ValueError(f"Unknown checkpoint selection: {checkpoint_selection}")
    patience, since_best = cfg.get("patience", 0), 0
    # Hours of training after which the run stops and reports what it has. None
    # keeps the old behaviour exactly.
    max_hours = cfg.get("max_hours")
    budget_hit = False
    stopped_by = "epochs"
    t0 = time.time()
    out_dir = os.path.join(args.out, cfg["name"], f"seed{seed}")
    control = RunControl(out_dir, cfg, info) if cfg.get("run_monitor", True) else None
    current_train_loss = None

    def validate(tag: str):
        nonlocal best, best_state, since_best
        nonlocal best_val_metrics, best_val_tag, best_val_index
        nonlocal best_threshold, last_threshold, last_val_metrics, last_val_tag, last_val_logits
        val_loss, m, val_logits, val_y = evaluate(
            model, val_loader, device, criterion, cfg["num_classes"], cfg, return_raw=True)
        last_val_logits = val_logits
        threshold = .5
        if cfg.get("binary_threshold") == "validation_prevalence":
            if cfg["num_classes"] != 2:
                raise ValueError("Binary threshold requested for nonbinary task")
            positive = int(val_y.sum())
            if not 0 < positive < len(val_y):
                raise ValueError("Validation threshold requires both classes")
            binary_logits = (val_logits[:, 1]-val_logits[:, 0]
                             if val_logits.ndim == 2 and val_logits.shape[1] == 2
                             else val_logits.reshape(-1))
            probabilities = 1 / (1 + np.exp(-np.clip(binary_logits, -80, 80)))
            threshold = float(np.sort(probabilities)[-positive])
            m = compute_metrics(val_y, val_logits, 2, threshold=threshold)
        last_threshold = threshold
        last_val_metrics = {metric: float(value) for metric, value in m.items()}
        last_val_tag = tag
        # The curve stays on the reported metric -- it is what rule 3 reads and
        # what the workbook's provenance notes quote -- while selection follows
        # select_key.
        val_curve.append(m[key])
        print(f"  {tag} val " + " ".join(f"{k}={v:.4f}" for k, v in m.items()), flush=True)
        improved = m[select_key] > best
        if improved:
            best, since_best = m[select_key], 0
            best_val_metrics = {metric: float(value) for metric, value in m.items()}
            best_val_tag, best_val_index = tag, len(val_curve) - 1
            best_threshold = threshold
            best_state = cpu_state_dict(model)
        else:
            since_best += 1
        if control is not None:
            control.record(tag=tag, val_loss=val_loss, metrics=m, logits=val_logits,
                           labels=val_y, lr=[g["lr"] for g in optimizer.param_groups],
                           train_loss=current_train_loss, best=best,
                           best_state=best_state if improved else None)
        model.train()

    # Staged finetune (LP-FT style): for the first N epochs only the tensors
    # that did NOT come from the checkpoint train (fresh tokenizer convs, head,
    # spatial_pe), so a random tokenizer cannot drag the pretrained encoder
    # off its solution before it has learned to speak the encoder's language.
    freeze_loaded_epochs = int(cfg.get("freeze_loaded_epochs", 0))
    loaded_keys = getattr(model, "_loaded_keys", set())
    if freeze_loaded_epochs and loaded_keys:
        n_frz = 0
        for pname, prm in model.named_parameters():
            if pname in loaded_keys:
                prm.requires_grad_(False)
                n_frz += 1
        print(f"  stage 1: {n_frz} checkpoint-loaded tensors frozen for "
              f"{freeze_loaded_epochs} epoch(s); fresh tensors train", flush=True)

    if cfg.get("validate_at_start"):
        # Add-on training: record the starting model's validation scores (they
        # must equal the reference's). It is not a selection candidate.
        validate("init |")
        best, best_state, since_best = -np.inf, None, 0
        best_val_metrics, best_val_tag, best_val_index = None, None, None

    epoch = 0
    for epoch in range(epochs):
        model.train()
        if freeze_loaded_epochs and loaded_keys and epoch == freeze_loaded_epochs:
            for pname, prm in model.named_parameters():
                if pname in loaded_keys:
                    prm.requires_grad_(True)
            since_best = 0          # stage-1 plateaus must not count toward patience
            print(f"  stage 2: all tensors trainable from epoch {epoch}", flush=True)
        running, step_scores = [], []
        # Opt-in step breakdown. Three rounds of inferring the bottleneck from
        # aggregate throughput were wrong (kernel launches, then Lustre reads,
        # then process packing), while an isolated profile of the same model and
        # loader measured a 535 samples/s ceiling against 31 observed. The parts
        # have to be timed inside the real loop, not next to it.
        prof_n = int(cfg.get("profile_steps", 0))
        prof = {"wait": 0.0, "h2d": 0.0, "fwd": 0.0, "bwd": 0.0, "opt": 0.0}
        _mark = time.time()
        accum = int(cfg.get("accum_steps", 1))
        train_batch_limit = len(train_loader)
        if cfg.get("drop_incomplete_accumulation"):
            train_batch_limit = (train_batch_limit // accum) * accum
            if not train_batch_limit:
                raise ValueError("No full effective batch for native LaBraM recipe")
        accumulated_examples = 0
        optimizer.zero_grad(set_to_none=True)
        for step, batch in enumerate(train_loader):
            if step >= train_batch_limit:
                break
            if prof_n:
                torch.cuda.synchronize(); prof["wait"] += time.time() - _mark
                _mark = time.time()
            X, y, prior = batch_to_device(batch, device, cfg)
            if prof_n:
                torch.cuda.synchronize(); prof["h2d"] += time.time() - _mark
                _mark = time.time()
            with amp_context(cfg, device):
                logits = model(X, **prior)
            # loss in fp32: bf16 cross-entropy over many classes loses enough
            # precision in the log-sum-exp to change the gradient direction
            logits, y = _flatten_seq(logits.float(), y)
            loss = criterion(logits, y) + host_loss(model, criterion, y)
            if log_scores:
                step_scores.append((window_keys(batch[0]), y.cpu().numpy(), logits.detach().cpu().numpy()))
            if cfg.get("source_aux_weight"):
                # Auxiliary source-group loss of the coupling gate (off by default).
                loss = loss + cfg["source_aux_weight"] * model.source_aux_loss(y)
            if not torch.isfinite(loss):
                raise FloatingPointError(f"Nonfinite loss at epoch {epoch}, batch {step}")
            if prof_n:
                torch.cuda.synchronize(); prof["fwd"] += time.time() - _mark
                _mark = time.time()
            # Gradient accumulation (accum_steps, default 1 = exact old
            # behaviour). Exists because attention memory scales with
            # batch x tokens^2, so on some corpora the physical batch that
            # fits is smaller than the effective batch the class balance
            # needs -- Siena at 0.95% positives wants an effective 128, but
            # (19,2000) windows OOM the 64GB MI210 above physical 32 (jobs
            # 386667, 387122). Equal-sized micro-batches with loss/accum
            # reproduce the large-batch mean-loss gradient exactly; the
            # scheduler steps once per OPTIMIZER step, not per micro-batch.
            # Accumulate summed example losses. Divide once per optimizer
            # update, including the final short group, instead of dropping it.
            examples = y.numel()
            (loss * examples).backward()
            accumulated_examples += examples
            if prof_n:
                torch.cuda.synchronize(); prof["bwd"] += time.time() - _mark
                _mark = time.time()
            if (step + 1) % accum == 0 or step + 1 == train_batch_limit:
                normalize_gradients(model.parameters(), accumulated_examples)
                if cfg.get("grad_clip"):
                    clip_gradients(model, cfg["grad_clip"])
                optimizer.step()
                if scheduler is not None:
                    scheduler.step()
                optimizer.zero_grad(set_to_none=True)
                accumulated_examples = 0
            running.append(loss.item())
            if prof_n:
                torch.cuda.synchronize(); prof["opt"] += time.time() - _mark
                if step + 1 >= prof_n:
                    tot = sum(prof.values()); n = prof_n * X.shape[0]
                    print(f"  [profile] {prof_n} steps, {n} samples, {tot:.2f}s "
                          f"= {n/tot:.1f} samples/s", flush=True)
                    for k, v in prof.items():
                        print(f"    {k:5s} {v:7.2f}s  {100*v/tot:5.1f}%", flush=True)
                    raise SystemExit(0)
                _mark = time.time()
            if control is not None and (step + 1) % 50 == 0 and control.requested():
                stopped_by = "operator_stop"
                break
            if eval_every_steps and (step + 1) % eval_every_steps == 0:
                current_train_loss = float(np.mean(running))
                validate(f"epoch {epoch} step {step + 1} |")

            # The wall-clock budget is also enforced at eval steps: TUAB epochs
            # run 3-14 h, so an epoch-end-only check can overshoot a 24 h wall
            # (PTS_big finished with 3 min to spare, 2026-09-04).
            if max_hours and (time.time() - t0) / 3600.0 >= max_hours:
                print(f"stopping: {max_hours}h wall-clock budget reached at "
                      f"epoch {epoch} step {step + 1}", flush=True)
                stopped_by = "time_budget"
                budget_hit = True
                break
        current_train_loss = float(np.mean(running))
        print(f"epoch {epoch:3d} | train_loss {current_train_loss:.4f}", flush=True)
        validate(f"epoch {epoch:3d} |")
        if log_scores:
            keys, labels, scores = (np.concatenate(v) for v in zip(*step_scores))
            np.savez(os.path.join(out_dir, f"host_scores_{epoch:02d}.npz"), keys=keys, y=labels, logits=scores,
                     val_logits=last_val_logits, steps=len(step_scores))
            torch.save({"model": cpu_state_dict(model), "config": cfg, "epoch": epoch},
                       os.path.join(out_dir, f"epoch_{epoch:02d}.pt"))
        if control is not None and control.requested():
            stopped_by = "operator_stop"
            break
        # A budget-interrupted epoch remains censored even when its final
        # validation also exhausts patience. Do not relabel it as normal early
        # stopping and admit it to the completed candidate matrix.
        if budget_hit:
            break
        # No early stop while the encoder is still frozen or the LR still warming
        # up: a stage-1 plateau is by construction, not a converged model (TUEP
        # ptS was cut at epoch 1 by exactly this, 2026-09-03).
        no_stop_before = freeze_loaded_epochs + int(cfg.get("warmup_epochs", 0))
        if patience and since_best >= patience and epoch >= no_stop_before:
            print(f"early stop: no val {key} gain for {patience} evals", flush=True)
            stopped_by = "patience"
            break
        # Wall-clock budget. Without it a run that cannot finish its epoch count
        # inside the partition limit produces NOTHING: result.json is written
        # after the test pass, so a TIMEOUT kills the process with the whole run
        # unrecorded -- which is how two TUAB seeds were lost at 12h. PACLock on
        # TUAB at batch 32 needs one epoch per ~14.5h and is configured for 20,
        # so it would always have ended that way.
        #
        # Breaking here instead keeps the best checkpoint, runs the test pass and
        # writes a real result, with `stopped_by` recording that the schedule did
        # not run to completion so the cell can never be read as if it had.
        if max_hours and (time.time() - t0) / 3600.0 >= max_hours:
            print(f"stopping: {max_hours}h wall-clock budget reached at "
                  f"epoch {epoch}", flush=True)
            stopped_by = "time_budget"
            break

    if control is not None and control.requested():
        control.finish_stop(best)
        control.restore_handlers()
        print(f"operator stop: {control.reason}; best checkpoint retained; test not evaluated", flush=True)
        return
    selected_threshold = best_threshold
    selected_val_metrics, selected_val_tag = best_val_metrics, best_val_tag
    selected_val_index = best_val_index
    selected_checkpoint = "best.pt"
    if checkpoint_selection == "terminal":
        # BIOT's released entrypoints enable Lightning's default unmonitored
        # ModelCheckpoint: ckpt_path='best' refers to its terminal checkpoint.
        # Retain validation-best for auditing, but report the native terminal
        # weights and the threshold computed by that same final validation.
        selected_checkpoint = "terminal.pt"
        selected_threshold = last_threshold
        selected_val_metrics, selected_val_tag = last_val_metrics, last_val_tag
        selected_val_index = len(val_curve) - 1
        path = os.path.join(out_dir, selected_checkpoint)
        torch.save({"model": cpu_state_dict(model),
                    "config": cfg, "validation": last_val_metrics,
                    "threshold": last_threshold, "selection": "terminal",
                    "stopped_by": stopped_by}, path + ".tmp")
        os.replace(path + ".tmp", path)
    elif best_state is not None:
        model.load_state_dict(best_state)
    if not cfg.get("evaluate_test", True):
        # Validation-only run (pilot): the test split is neither loaded nor scored.
        atomic_json(os.path.join(out_dir, "validation_result.json"), {
            "name": cfg["name"], "seed": seed, "best_val": float(best),
            "selection_metric": select_key, "best_val_tag": best_val_tag,
            "best_val_index": best_val_index, "best_val_metrics": best_val_metrics,
            "val_curve": [float(v) for v in val_curve], "epochs_run": epoch + 1,
            "stopped_by": stopped_by, "wall_time_sec": time.time() - t0,
            "test_evaluated": False, "config": cfg})
        print(f"-> {out_dir}/validation_result.json (test not evaluated)", flush=True)
        if control is not None:
            control.restore_handlers()
        return
    _, test_m, test_logits, test_y = evaluate(
        model, test_loader, device, criterion, cfg["num_classes"], cfg,
        return_raw=True)
    if cfg.get("binary_threshold") == "validation_prevalence":
        test_m = compute_metrics(test_y, test_logits, 2, threshold=selected_threshold)
    print("test | " + " ".join(f"{k}={v:.4f}" for k, v in test_m.items()), flush=True)

    # Hard rule 3 is evaluated here so it travels with the result.
    # The check needs to know what "chance" is on this corpus. For PR-AUC that
    # is the val positive rate, not a constant -- CHB-MIT is 0.71% positive.
    val_counts = (info.get("class_counts") or {}).get("val")
    prevalence = None
    if val_counts and len(val_counts) == 2 and sum(val_counts):
        prevalence = val_counts[1] / sum(val_counts)
    diagnostic = epoch0_peak_check(val_curve, key, cfg["num_classes"],
                                  prevalence, None)
    # A weak score or first-evaluation peak is a diagnostic, not permission to
    # remove a completed seed. Test scores never decide result admissibility.
    verdict = {"ok": stopped_by in ("epochs", "patience"),
               "status": "complete" if stopped_by in ("epochs", "patience") else "incomplete",
               "reason": stopped_by}

    out_dir = os.path.join(args.out, cfg["name"], f"seed{seed}")
    os.makedirs(out_dir, exist_ok=True)
    # Per-window test scores beside result.json (diagnosis needs them: the
    # Siena incident, AUROC 0.87 vs AUC-PR 0.07, was unattributable without
    # per-subject scores). Placed AFTER out_dir exists -- the first version
    # of this dump referenced an undefined run_dir and killed SIENA_d2 at
    # the finish line after a completed 2h training.
    np.savez_compressed(os.path.join(out_dir, "test_scores.npz"),
                        logits=test_logits.astype(np.float32), y=test_y)
    result = {
        "name": cfg["name"],
        "dataset": dataset,
        "model": cfg["model"],
        "group": cfg.get("group"),
        "seed": seed,
        "n_params_M": n_params,
        "primary_metric": key,
        "test": test_m,
        "best_val": float(best),
        "binary_threshold": selected_threshold if cfg["num_classes"] == 2 else None,
        "checkpoint_selection": checkpoint_selection,
        "selected_checkpoint": selected_checkpoint,
        # Keep best_val as the selection score for backward compatibility.
        # These metrics belong to exactly the same selected model state.
        "selected_validation": {
            "selection_metric": select_key if checkpoint_selection == "validation_best" else None,
            "early_stopping_metric": select_key,
            "tag": selected_val_tag,
            "evaluation_index": selected_val_index,
            "metrics": selected_val_metrics,
        } if selected_val_metrics is not None else None,
        "val_curve": [float(v) for v in val_curve],
        "verdict": verdict,
        "validation_diagnostic": diagnostic,
        "epochs_run": epoch + 1,
        # "epochs" | "patience" | "time_budget" -- a cell stopped by the budget
        # was not trained to its own schedule and must be reported as such.
        "stopped_by": stopped_by,
        "wall_time_sec": time.time() - t0,
        "config": cfg,
        "data_manifest_created": info["manifest"].get("created_utc"),
        "class_counts": info["class_counts"],
        "input_contract": info.get("input_contract"),
    }
    # Learned coupling gates, reported per corpus in the paper: |beta_b|
    # (fused-row blend, zero-init) and gamma_b (interaction-row gate,
    # unit-init). Finetune runs keep no checkpoint, so this is the only
    # record of what each task retained.
    try:
        fe = getattr(model, "frontend", None)
        gates = {}
        if fe is not None and hasattr(fe, "fusion_beta"):
            gates["beta_norm"] = fe.fusion_beta.detach().norm(dim=-1).cpu().tolist()
        if fe is not None and hasattr(fe, "interaction_gate"):
            gates["gamma"] = fe.interaction_gate.detach().cpu().tolist()
        if gates:
            result["gates"] = gates
    except Exception as e:                                    # noqa: BLE001
        print(f"[gates] not recorded: {type(e).__name__}: {e}", flush=True)
    atomic_json(os.path.join(out_dir, "result.json"), result)
    print(f"-> {out_dir}/result.json", flush=True)
    if control is not None:
        control.restore_handlers()


if __name__ == "__main__":
    main()
