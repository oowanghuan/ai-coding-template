# Actual Linux quality run: failed before checker start, cleanup verified

This was one actual bounded run, not another preparation-only review. Prepare and handoff completed. Record failed before starting the checker because the pinned host Python 3.9.6 rejects Docker's nine-digit fractional-second timestamp. Aggregate and Gate did not run. Independent review verified cleanup of the original case, seed and derived image; the original unknown record remains unchanged.

| Phase | Actual observation |
|---|---|
| Fixed copy | Five exact source copies installed after independent review; original config/history and 11 bootstrap outputs preserved |
| Prepare | 14 daemon steps completed, 28 raw streams, 35 preparation records; never-started original seed and derived image verified |
| Handoff | Fixed isolated helper completed 23 steps; exact 67 inputs unchanged and helper resources removed with original-ID absence observations; produced the original plan |
| Record | Exit 2; six daemon steps: create, created inspect, cleanup inspect/stopped/remove/absence. No start-case, created receipt, terminal receipt or checker execution |
| Aggregate / Gate | NOT_RUN; original orchestration blocks further ordinary phases after unknown |
| Retirement | Seven cleanup calls; original case absent, retained never-started seed removed/absent, original image removed/absent; all control children exited |

The original window was created once at **2026-12-07 07:08:18.507579 UTC**, expiring at **07:23:18.507579 UTC**. It was not renewed. The failed slot and original run/case IDs are retained; no replacement run or retry was used to obtain a passing result. Retirement is terminal compensation, not recovery into accepted work.

The created-container observation contains `2026-12-07T07:16:00.143087927Z`. Both Lead and non-author used only the pinned host Python standard library to reproduce `ValueError` when parsing that original timestamp with `datetime.fromisoformat` after replacing `Z`. No candidate module was imported for diagnosis. The container boundary was verified again during cleanup; the first failing source statement is the Created timestamp check before writing `created.json` or starting the checker. Earlier Python 3.12 container tests did not establish Python 3.9 host compatibility.

Original preparation: `cc67ec78aa0efb0ea88ae72a97374e372de9a6b88b5fba98671f3b1dde98039d`.
Preparation manifest: `aa26eb87340b0b1f73ffcc9c3573f9208c6a57612350e858bc81c3b6c91cfcb4`.
Plan: `06a4b132e7593a6d19db0ebdba1e3fa4f9b92874a551a452e93cfe9ce83dd885`.
Final operation after retirement: `62947c8f27d3b8781bc7ffc455f756aa75134105a4201d93ee2ce0e150f19eba`, with `unknown=true` retained.

See [frozen result](SNAPSHOT.json), [independent retirement/failure review](runtime/independent/retire-result.json), [original projected operation](control/operation.json), [record logs](T/record-logs/01.stdout) and [raw/public mapping](RAW-PUBLIC-HASHES.json). The frozen export manifest `ab1a3183ddc3c39739f1fea3421308e54dbb9e7449a0470c9019e161e37ad15e` binds 200 entries plus itself; this README is a subsequent navigation file. Six binary originals remain private with complete hashes and member evidence in [binary proofs](OMITTED-BINARY-PROOFS.json). Public home-prefix projections are not installable runtime inputs.

This local Mac-hosted Linux container run is not the Ubuntu Codex Worker and is not a completed website. The product console still invokes the synthetic fixture in `console_fixture_app.py` / `console_execution.py`; resource visibility does not connect the real CLI. The native first-delivery work package must implement the trusted Ubuntu invocation, original Store operation/receipt and artifact binding, and actual quality-result return to the page. No synthetic result may be relabeled as native execution. Full website delivery, real Worker first-task/Gate, Lite and #15/S15 remain open.
