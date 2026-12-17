"""Read-only leakage audit. No model fitting, relabeling, grouping or split changes.

python -m sqlidata.leakage_audit --input-dir data/processed --output docs/R1-DATA-02.json
Only aggregate counts and source-file/line references are exported, never values,
parameter names, raw requests or content fingerprints. Thresholds are audit
constants declared in Config, not learned from any split.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
import hashlib
import html
from itertools import combinations
import json
from pathlib import Path
import re
import os
import tempfile
import unicodedata
from urllib.parse import unquote, unquote_plus

from .schema import from_dict, sha256_file

SPLITS = ('train', 'val', 'test', 'other_attack')
SENSITIVE = re.compile(r'(session|sessid|(^|[_-])sid($|[_-])|token|auth|password|passwd|secret|api.?key|csrf|nonce)', re.I)
SQL_WORDS = {'select', 'union', 'insert', 'delete', 'drop', 'update', 'from', 'where', 'sleep', 'benchmark'}


@dataclass(frozen=True)
class Config:
    selected_headers: tuple[str, ...] = ()
    url_layers: int = 3
    near_threshold: float = 0.9
    near_min_length: int = 12
    shingle: int = 5
    num_perm: int = 128
    seed: int = 42
    max_candidates: int = 2_000_000
    max_trace_groups: int = 20

    def validate(self):
        if not 0 <= self.url_layers <= 3:
            raise ValueError('URL layers must be between 0 and 3')
        if not 0 < self.near_threshold < 1:
            raise ValueError('near threshold must be in (0, 1)')
        if self.shingle < 1 or self.near_min_length < self.shingle or self.num_perm < 16:
            raise ValueError('invalid near-match configuration')
        if self.max_candidates < 1 or self.max_trace_groups < 0:
            raise ValueError('invalid audit budget')
        if isinstance(self.selected_headers, str):
            raise ValueError('selected_headers must be a sequence')


def normalize(value: str, location: str, layers: int = 3) -> str:
    """URL decode <=3 passes, HTML decode once, NFKC, lowercase, strip.

    '+' is a form-space only in query/form; JSON/cookie/header retain literal '+'.
    Malformed UTF-8 uses replacement characters (lossy, counted separately).
    """
    if not 0 <= layers <= 3:
        raise ValueError('URL layers must be between 0 and 3')
    decoder = unquote_plus if location in ('query', 'form') else unquote
    for _ in range(layers):
        decoded = decoder(value, encoding='utf-8', errors='replace')
        if decoded == value:
            break
        value = decoded
    return unicodedata.normalize('NFKC', html.unescape(value)).lower().strip()


def common_value(value: str) -> bool:
    """Conservative triage, not a SQLi labeler. Labels are never changed."""
    if len(value) < 12 or value.isdecimal():
        return True
    words = set(value.split())
    name_like = len(value) <= 60 and all(c.isalpha() or c.isspace() for c in value)
    return name_like and not words.intersection(SQL_WORDS)


def category(values, record_ids, records):
    labels = {records[i]['label'] for i in record_ids}
    if all(common_value(v) for v in values):
        if labels == {0}:
            return 'common_benign_context'
        return 'common_or_short_mixed_context' if len(labels) > 1 else 'insufficient_evidence'
    if len(labels) > 1:
        return 'label_context_conflict'
    if labels == {1}:
        return 'sqli_context_candidate'
    return 'insufficient_evidence'


def _matrix(labels):
    return {a: {b: 0 for b in labels} for a in labels}


def exact_summary(index, records, splits, sources, classify=False, trace_limit=20):
    split_matrix, source_matrix = _matrix(splits), _matrix(sources)
    involved, cross_split, cross_source = set(), set(), set()
    duplicates = occurrences = 0
    categories, cross_categories = Counter(), Counter()
    conflicts = cross_source_conflicts = 0
    trace = []
    for key in sorted(index):
        ids = index[key]
        ss = sorted({records[i]['split'] for i in ids})
        src = sorted({records[i]['source'] for i in ids})
        for a in ss:
            for b in ss:
                split_matrix[a][b] += 1
        for a in src:
            for b in src:
                source_matrix[a][b] += 1
        if len(ids) < 2:
            continue
        duplicates += 1
        involved.update(ids)
        occurrences += len(ids) - 1
        if len(ss) > 1:
            cross_split.update(ids)
        if len(src) > 1:
            cross_source.update(ids)
        cat = category([key], ids, records) if classify else 'raw_request_identity'
        categories[cat] += 1
        if len(ss) > 1:
            cross_categories[cat] += 1
        if len({records[i]['label'] for i in ids}) > 1:
            conflicts += 1
            cross_source_conflicts += len(src) > 1
        if len(trace) < trace_limit and (len(ss) > 1 or len(src) > 1):
            trace.append({'category': cat, 'record_count': len(ids),
                          'references': [records[i]['ref'] for i in sorted(ids)[:6]],
                          'references_truncated': len(ids) > 6})
    total = len(records)
    return {'unique_signatures': len(index), 'duplicate_groups': duplicates,
            'redundant_record_memberships': occurrences,
            'records_in_duplicate_groups': len(involved),
            'record_duplicate_rate': len(involved) / total if total else 0,
            'cross_split_records': len(cross_split),
            'cross_split_record_rate': len(cross_split) / total if total else 0,
            'cross_source_records': len(cross_source),
            'categories': dict(categories), 'cross_split_categories': dict(cross_categories),
            'label_context_conflict_groups': conflicts,
            'cross_source_label_context_conflict_groups': cross_source_conflicts,
            'split_matrix': split_matrix, 'source_matrix': source_matrix,
            'trace_groups': trace}


def near_summary(index, records, splits, sources, config):
    from datasketch import MinHash, MinHashLSH
    texts = sorted(v for v in index if len(v) >= config.near_min_length and not common_value(v))
    lsh = MinHashLSH(threshold=config.near_threshold, num_perm=config.num_perm)
    shingles, candidates_checked = [], 0
    split_matrix, source_matrix = _matrix(splits), _matrix(sources)
    categories, cross_categories = Counter(), Counter()
    involved, cross_records = set(), set()
    matches = cross_pairs = cross_source_pairs = conflicts = source_conflicts = 0
    truncated = False
    trace = []
    for i, text in enumerate(texts):
        gram = {text[j:j+config.shingle] for j in range(len(text)-config.shingle+1)}
        mh = MinHash(num_perm=config.num_perm, seed=config.seed)
        mh.update_batch([g.encode('utf-8', 'surrogatepass') for g in sorted(gram)])
        for j in sorted(map(int, lsh.query(mh))):
            if candidates_checked >= config.max_candidates:
                truncated = True
                break
            candidates_checked += 1
            other = shingles[j]
            similarity = len(gram & other) / len(gram | other)
            if similarity < config.near_threshold:
                continue
            left, right = index[texts[j]], index[text]
            # A match wholly within a single request is not inter-record leakage.
            if len(left | right) < 2:
                continue
            ids = left | right
            matches += 1
            involved.update(ids)
            ss_edges, src_edges = set(), set()
            for a in {records[k]['split'] for k in left}:
                for b in {records[k]['split'] for k in right}:
                    if a != b or len({k for k in left | right if records[k]['split'] == a}) > 1:
                        ss_edges.add(tuple(sorted((a, b))))
            for a in {records[k]['source'] for k in left}:
                for b in {records[k]['source'] for k in right}:
                    if a != b or len({k for k in left | right if records[k]['source'] == a}) > 1:
                        src_edges.add(tuple(sorted((a, b))))
            for a, b in ss_edges:
                split_matrix[a][b] += 1
                if a != b:
                    split_matrix[b][a] += 1
            for a, b in src_edges:
                source_matrix[a][b] += 1
                if a != b:
                    source_matrix[b][a] += 1
            cross = any(a != b for a, b in ss_edges)
            source_cross = any(a != b for a, b in src_edges)
            cross_pairs += cross
            cross_source_pairs += source_cross
            if cross:
                cross_records.update(ids)
            cat = category([texts[j], text], ids, records)
            categories[cat] += 1
            if cross:
                cross_categories[cat] += 1
            conflict = len({records[k]['label'] for k in ids}) > 1
            conflicts += conflict
            source_conflicts += conflict and source_cross
            if len(trace) < config.max_trace_groups and (cross or source_cross):
                trace.append({'category': cat, 'jaccard': round(similarity, 6),
                              'references': [records[k]['ref'] for k in sorted(ids)[:6]],
                              'references_truncated': len(ids) > 6})
        if truncated:
            break
        shingles.append(gram)
        lsh.insert(str(i), mh)
    total = len(records)
    return {'eligible_unique_values': len(texts), 'candidate_pairs_checked': candidates_checked,
            'matched_distinct_value_pairs': matches, 'cross_split_value_pairs': cross_pairs,
            'cross_source_value_pairs': cross_source_pairs, 'records_in_near_matches': len(involved),
            'record_near_rate': len(involved) / total if total else 0,
            'cross_split_records': len(cross_records),
            'cross_split_record_rate': len(cross_records) / total if total else 0,
            'categories': dict(categories), 'cross_split_categories': dict(cross_categories),
            'label_context_conflict_pairs': conflicts,
            'cross_source_label_context_conflict_pairs': source_conflicts,
            'split_matrix': split_matrix, 'source_matrix': source_matrix,
            'budget_truncated': truncated, 'exhaustive': False, 'trace_pairs': trace}


def audit_samples(entries, config=Config()):
    """entries: iterable of (Sample, opaque file/line reference).

    References should contain no content or parameter names. The CLI generates
    them itself. Values/fingerprints exist in memory only, not the result.
    """
    config.validate()
    records, raw_index, exact, normalized = [], defaultdict(set), defaultdict(set), defaultdict(set)
    counts, params, excluded, errors = Counter(), Counter(), Counter(), Counter()
    for sample, ref in entries:
        sample.validate()
        split = sample.split or 'unassigned'
        i = len(records)
        records.append({'source': sample.source, 'split': split, 'label': sample.label, 'ref': ref})
        counts[(sample.source, split)] += 1
        raw_index[hashlib.sha256(sample.raw.encode('utf-8', 'surrogatepass')).hexdigest()].add(i)
        try:
            values = sample.ml_parameters(config.selected_headers)
        except (ValueError, RecursionError):
            errors['unparseable_parameter_container_records'] += 1
            # Keep independently parseable fields, without guessing body content.
            from dataclasses import replace
            fallback = replace(sample, body='', content_type='')
            values = fallback.ml_parameters(config.selected_headers)
        for location, name, value in values:
            if SENSITIVE.search(name):
                excluded['sensitive_named_parameters'] += 1
                continue
            params[location] += 1
            exact[value].add(i)
            norm = normalize(value, location, config.url_layers)
            if '\ufffd' in norm:
                errors['parameters_with_replacement_character'] += 1
            normalized[norm].add(i)
    splits = sorted({r['split'] for r in records}, key=lambda x: (SPLITS.index(x) if x in SPLITS else 9, x))
    sources = sorted({r['source'] for r in records})
    return {'configuration': asdict(config), 'records': len(records),
            'counts': [{'source': src, 'split': sp, 'records': n} for (src, sp), n in sorted(counts.items())],
            'sources_present': sources, 'cross_source_evaluable': len(sources) > 1,
            'parameters_audited': sum(params.values()), 'parameters_by_location': dict(params),
            'exclusions': dict(excluded), 'coverage_warnings': dict(errors),
            'raw_exact': exact_summary(raw_index, records, splits, sources, trace_limit=config.max_trace_groups),
            'parameter_exact': exact_summary(exact, records, splits, sources, True, config.max_trace_groups),
            'parameter_normalized': exact_summary(normalized, records, splits, sources, True, config.max_trace_groups),
            'parameter_near': near_summary(normalized, records, splits, sources, config)}


def load_entries(directories):
    entries, files = [], []
    seen_paths = set()
    for directory in directories:
        for split in SPLITS:
            path = (Path(directory) / (split + '.jsonl')).resolve()
            if not path.exists():
                continue
            if path in seen_paths:
                raise ValueError('duplicate input file')
            seen_paths.add(path)
            file_id = f'input-{len(files)+1}/{split}.jsonl'
            files.append({'file_id': file_id, 'path': str(path), 'sha256': sha256_file(str(path))})
            with path.open(encoding='utf-8') as f:
                for line_number, line in enumerate(f, 1):
                    if not line.strip():
                        continue
                    try:
                        s = from_dict(json.loads(line))
                        if s.split != split:
                            raise ValueError('split/file mismatch')
                    except (ValueError, TypeError, KeyError):
                        raise ValueError(f'invalid record at {file_id}:{line_number}') from None
                    entries.append((s, f'{file_id}:{line_number}'))
    if not files:
        raise ValueError('no processed JSONL files found')
    return entries, files


def safe_output(path, input_dirs):
    target = Path(path).resolve()
    if target.suffix.lower() != '.json':
        raise ValueError('output must be a JSON report')
    if any(part.lower() in ('raw', 'processed') for part in target.parts):
        raise ValueError('report output cannot be in raw/processed')
    if any(target.is_relative_to(Path(d).resolve()) for d in input_dirs):
        raise ValueError('report output cannot be inside an input directory')
    return target


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input-dir', action='append', required=True)
    ap.add_argument('--output', required=True)
    ap.add_argument('--selected-header', action='append', default=[])
    a = ap.parse_args(argv)
    try:
        output = safe_output(a.output, a.input_dir)
        entries, files = load_entries(a.input_dir)
        report = audit_samples(entries, Config(selected_headers=tuple(a.selected_header)))
        for item in files:
            if sha256_file(item['path']) != item['sha256']:
                raise ValueError('input changed during audit; report not saved')
        report['input_files'] = files
        report['input_integrity'] = 'unchanged'
        # Atomic replacement also avoids truncating an existing hard-linked file.
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=output.parent,
                                             prefix='.leakage-audit-', suffix='.tmp', delete=False) as f:
                temp_path = Path(f.name)
                f.write(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
            os.replace(temp_path, output)
        finally:
            if temp_path is not None and temp_path.exists():
                temp_path.unlink()
    except (ValueError, OSError):
        # No payload fragments, malformed JSON or secret-bearing exception text.
        ap.exit(2, 'Audit failed: invalid input/configuration/output or changed input; no payload details emitted.\n')
    print(f'Audit complete: {report["records"]} records; {len(files)} files; input integrity unchanged.')


if __name__ == '__main__':
    main()
