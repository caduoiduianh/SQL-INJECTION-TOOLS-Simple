# R1-FIX-01 — implementation and compatibility notes

Research scope: raw HTTP input; parameter scores aggregated by max for request scoring.
Detection inputs: query, form, JSON, cookie and explicitly selected headers. Path is
not a detection feature. Request-level source labels are not parameter ground truth.

## Interfaces

- JSONL fields and schema version 1.0 are unchanged; existing v0 files remain untouched.
- `values()` retains its previous result for R2/R3 compatibility. New integrations
  should use `ml_parameters(selected_headers=())` (location, name, value triples),
  or `ml_values()`. Form %-encoding is retained. JSON leaves are traversed using
  JSON pointer names. Header selection is explicit, empty by default.
- `dedup_values()` contains path and legacy content for dedup/audit only.
  Near-dedup/grouping results will differ from v0; never overwrite v0 to compare.
- No model or score aggregation was implemented in this data-only change.
- `parse_raw()` preserves the original string and body, accepts CRLF/LF/CR header
  separators, and rejects a missing separator. It does not truncate or repair body
  based on Content-Length. Raw byte preservation is limited by the existing str
  schema: callers must retain/declare the original byte decoding.
- Builders construct UTF-8 representations and emit at most one correct
  Content-Length, including explicit zero-length bodies.
- Validation raises ValueError instead of AssertionError. Adapter handlers were
  updated. External callers catching AssertionError must update their handlers.
  Reading JSONL now validates records. `validate(processed=True)` requires group
  and split. Optional `body_encoding` enables byte-length validation without
  guessing the source encoding.
- Gold is rejected by training dedup and automatic splitting, before mutation.
  A separate gold evaluation workflow is required; no allocation policy was chosen.
- SR-BH reads a stable CSV twice. Pass one discovers canonical content keys and
  all labels; pass two collapses same-label copies only. Conflicting label
  representatives bypass sampling caps and reach common dedup, which removes
  the entire conflicting group. Counters document preserved conflicts. Caps
  describe non-conflicting valid unique records, not total returned rows.
  Memory remains proportional to the number of unique content keys.
- `audit.text_of()` uses the explicit ML view. Audit was not executed.

## Deferred before a v1 release

- Choose selected headers with R2/R4 and carry that configuration through scrub,
  dedup and feature extraction. Current scrub removes many headers and common
  exact dedup ignores headers. Do not claim header detection coverage yet.
- Decide handling of source-positive requests whose evidence exists only in the
  excluded path. Their source labels were not silently changed in this patch.
- Resolve disputed probe/malformed SQL labels and independent evaluation of
  heuristic labels; existing labeling rules remain unchanged.
- Cross-source parameter leakage audit, independent gold workflow, lab benign
  Vietnamese/hard negatives and reproducible full-source build are still pending.
- Duplicate JSON keys and repeated HTTP headers are preserved in raw, but the
  current parsed dictionaries keep the last value. Full transport framing
  (chunked, pipelined messages, conflicting length headers) is not implemented.
- Session-cookie filtering and scrub still have different matching policies;
  settle the shared policy before freezing.
- No build, model tuning, or audit on test was performed.

## Environment

Dedicated `.venv` using Python 3.12.10; no system Python or Windows policy changes.
Exact installed dependencies are recorded in `requirements-fix01.txt`.
Windows Application Control blocked DLLs in the initial pandas 3.1.0 and
scikit-learn 1.9.1 installation; resolved by installing pandas 2.2.3 and scikit-learn 1.6.1 in the venv.
No Windows security policy was changed.

Run tests from this folder in PowerShell:

```powershell
$env:PYTHONPATH = 'src'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests -q
```

The existing basic suite only reads v0 for structural integrity; it does not fit
or score any model. New regression tests use synthetic input and temporary files.
Dataset hashes before changes are retained in `.r1-fix-01-data-hashes.json`.


## Final validation — 2026-10-23

- Full pytest suite: **59 PASS, 0 FAIL, 0 SKIP** in 5.34 seconds.
  Existing suites: 8 tests. New R1-FIX-01 regression cases: 51.
- Initial full collection failed on Windows Application Control DLL blocks;
  the final run above succeeded after the venv dependency adjustment.
- `pip check`: no broken requirements.
- SHA-256 comparison: all 16 tracked source/document/processed files unchanged,
  including manifest.json and audit.json. No dataset build or model audit ran.
- Read compatibility with existing v0 is covered by the existing structural
  test; no test-set model fitting, scoring or tuning was performed.
- Foundation fixes are ready for the next integration stage. A v1 candidate
  still requires agreed header configuration, treatment of path-only positive
  source labels, cross-source leakage checks and the pending label/lab work.
