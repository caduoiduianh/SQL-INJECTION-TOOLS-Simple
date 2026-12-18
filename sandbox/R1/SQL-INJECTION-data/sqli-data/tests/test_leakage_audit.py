"""Synthetic leakage-audit tests; never fit a model or modify real datasets."""
from dataclasses import replace
import json
from pathlib import Path

import pytest

from sqlidata.leakage_audit import Config, audit_samples, normalize, safe_output, load_entries, main
from sqlidata.rawhttp import compose_raw, enc
from sqlidata.schema import Sample, to_jsonl_line


def record(value='payload', split='train', source='httpparams', label=1, path='/x', location='query'):
    headers = []
    body = ''
    target = path
    if location == 'query':
        target += '?q=' + value
    elif location == 'form':
        headers.append(('Content-Type', 'application/x-www-form-urlencoded'))
        body = 'q=' + value
    elif location == 'json':
        headers.append(('Content-Type', 'application/json'))
        body = json.dumps({'q': value})
    elif location == 'cookie':
        headers.append(('Cookie','q='+value))
    elif location == 'header':
        headers.append(('X-Input',value))
    from sqlidata.rawhttp import parse_raw
    return Sample(source=source, label=label, split=split, group_id='g'+split,
                  **parse_raw(compose_raw('POST' if body else 'GET',target,headers,body)))


def run(records, **kwargs):
    return audit_samples([(s, f'fixture:{i+1}') for i,s in enumerate(records)], Config(**kwargs))


@pytest.mark.parametrize('value,location,expected', [
    ('%252527','query',"'"), ('%25252527','query','%27'),
    ('%26%2339%3B','query',"'"), ('ＳＥＬＥＣＴ','json','select'),
    ('A+B','query','a b'), ('A+B','form','a b'), ('A+B','json','a+b'),
    ('A+B','cookie','a+b'), ('A+B','header','a+b'),
    ('&lt;X&gt;','json','<x>'), (' É ','json','é')])
def test_normalization(value,location,expected):
    assert normalize(value,location)==expected


def test_raw_identity_and_cross_split_counts():
    a=record();b=replace(a,split='val')
    report=run([a,b])
    assert report['raw_exact']['duplicate_groups']==1
    assert report['raw_exact']['split_matrix']['train']['val']==1
    assert report['raw_exact']['record_duplicate_rate']==1
    assert report['raw_exact']['cross_split_records']==2


def test_parameter_identity_ignores_path_and_location():
    report=run([record('same',path='/first'),record('same',split='test',path='/other',location='form')])
    assert report['raw_exact']['duplicate_groups']==0
    assert report['parameter_exact']['duplicate_groups']==1
    assert report['parameter_exact']['split_matrix']['train']['test']==1


def test_path_only_not_audited_as_ml_value():
    a=record('different1',path='/sameSQL')
    b=record('different2',path='/sameSQL',split='test')
    report=run([a,b])
    assert report['parameter_normalized']['duplicate_groups']==0
    assert report['parameter_near']['matched_distinct_value_pairs']==0


def test_decode_match_and_cross_source_context_conflict():
    a=record('%2527',source='httpparams',label=0)
    b=record("'",split='test',source='csic2010',label=1)
    report=run([a,b])
    assert report['cross_source_evaluable']
    assert report['parameter_exact']['duplicate_groups']==0
    summary=report['parameter_normalized']
    assert summary['source_matrix']['httpparams']['csic2010']==1
    assert summary['label_context_conflict_groups']==1
    assert summary['cross_source_label_context_conflict_groups']==1
    assert summary['categories']=={'common_or_short_mixed_context':1}


def test_common_benign_vs_sqli_context():
    common=run([record('123',label=0),record('123',label=0,split='val')])
    assert common['parameter_normalized']['categories']=={'common_benign_context':1}
    payload=enc("1' UNION SELECT long_column FROM users--")
    risk=run([record(payload),record(payload,split='val',path='/other')])
    assert risk['parameter_normalized']['categories']=={'sqli_context_candidate':1}
    weak=run([record('123'),record('123',split='val')])
    assert weak['parameter_normalized']['categories']=={'insufficient_evidence':1}


def test_near_match_verified_and_exact_excluded():
    a="' union select " + " ".join(f"column_{i:04x}" for i in range(80)) + ' from table_a--'
    b=a.replace('table_a','table_b')
    report=run([record(enc(a)),record(enc(b),split='test',source='srbh2020'),
                record(enc(a),split='val')])
    near=report['parameter_near']
    assert near['matched_distinct_value_pairs']==1
    assert near['cross_source_value_pairs']==1
    assert near['split_matrix']['train']['test']==1
    assert near['split_matrix']['test']['val']==1
    assert near['record_near_rate']==1
    assert near['exhaustive'] is False
    assert report['parameter_normalized']['duplicate_groups']==1


def test_single_request_repeated_values_not_inter_record_duplicates():
    a=record('same&q=same')
    report=run([a])
    assert report['parameters_audited']==2
    assert report['parameter_exact']['duplicate_groups']==0


def test_privacy_secrets_and_payloads_absent_in_output():
    secret='NEVER_EXPORT_0123456789'
    raw=compose_raw('POST','/private?q='+secret, [
        ('Cookie',f'PHPSESSID={secret}; csrf_token={secret}'),
        ('Authorization',secret),('Content-Type','application/x-www-form-urlencoded')],
        f'api_key={secret}&password={secret}')
    from sqlidata.rawhttp import parse_raw
    a=Sample(source='httpparams',label=1,split='train',**parse_raw(raw))
    report=run([a,replace(a,split='test')],selected_headers=('authorization',))
    serialized=json.dumps(report)
    assert secret not in serialized and '/private' not in serialized
    assert 'PHPSESSID' not in serialized and 'api_key' not in serialized
    assert report['exclusions']['sensitive_named_parameters']>0


def test_header_opt_in_and_malformed_json_coverage():
    a=record('only-in-header',location='header')
    assert run([a])['parameters_audited']==0
    assert run([a],selected_headers=('x-input',))['parameters_audited']==1
    bad=record('x',location='json')
    raw=compose_raw('POST','/x?q=still-visible',[('Content-Type','application/json')],'{invalid')
    from sqlidata.rawhttp import parse_raw
    bad=Sample(source='httpparams',label=0,**parse_raw(raw))
    r=run([bad])
    assert r['coverage_warnings']['unparseable_parameter_container_records']==1
    assert r['parameters_audited']==1


def test_deterministic_and_no_mutation():
    records=[record('abc'),record('ABC',split='val')]
    before=[to_jsonl_line(s) for s in records]
    assert run(records)==run(records)
    assert before==[to_jsonl_line(s) for s in records]


@pytest.mark.parametrize('kwargs',[{'url_layers':4},{'near_threshold':1},{'max_candidates':0}])
def test_invalid_configuration(kwargs):
    with pytest.raises(ValueError):
        run([],**kwargs)


def test_missing_sources_are_not_claimed():
    report=run([record()])
    assert report['sources_present']==['httpparams']
    assert report['cross_source_evaluable'] is False
    assert list(report['parameter_normalized']['source_matrix'])==['httpparams']


def test_output_guard_and_cli_input_integrity(tmp_path):
    inputs=tmp_path/'processed';inputs.mkdir()
    p=inputs/'train.jsonl';p.write_text(to_jsonl_line(record())+'\n',encoding='utf-8')
    original=p.read_bytes()
    with pytest.raises(ValueError):safe_output(inputs/'report.json',[inputs])
    with pytest.raises(ValueError):safe_output(tmp_path/'raw'/'report.json',[inputs])
    out=tmp_path/'report.json'
    main(['--input-dir',str(inputs),'--output',str(out)])
    assert p.read_bytes()==original
    assert json.loads(out.read_text())['input_integrity']=='unchanged'
    entries,files=load_entries([inputs])
    assert len(entries)==len(files)==1


def test_invalid_input_error_does_not_echo_secret(tmp_path,capsys):
    inputs=tmp_path/'input';inputs.mkdir()
    (inputs/'train.jsonl').write_text('{SENSITIVE_INVALID_JSON',encoding='utf-8')
    with pytest.raises(SystemExit):
        main(['--input-dir',str(inputs),'--output',str(tmp_path/'out.json')])
    assert 'SENSITIVE_INVALID_JSON' not in capsys.readouterr().err


def test_near_budget_is_explicit():
    base = "' union select " + " ".join(f"column_{i:04x}" for i in range(80))
    records=[record(enc(base+f' from table_{suffix}--'),split=split)
             for suffix,split in zip('abc',['train','val','test'])]
    result=run(records,max_candidates=1)['parameter_near']
    assert result['candidate_pairs_checked']==1
    assert result['budget_truncated'] is True
    assert result['exhaustive'] is False


def test_replacement_decoding_is_reported():
    report=run([record('%FF')])
    assert report['coverage_warnings']['parameters_with_replacement_character']==1


def test_long_value_conflicting_request_context_not_automatically_relabelled():
    payload=enc("' union select customer_column from a_table--")
    records=[record(payload,label=0),record(payload,label=1,split='test',source='srbh2020')]
    before=[s.label for s in records]
    report=run(records)
    assert report['parameter_normalized']['categories']=={'label_context_conflict':1}
    assert [s.label for s in records]==before

def test_raw_identity_with_conflicting_source_labels():
    a=record('one')
    report=run([a,replace(a,source='csic2010',label=0,split='test')])
    assert report['raw_exact']['cross_source_label_context_conflict_groups']==1


def test_near_candidates_are_checked_with_true_jaccard(monkeypatch):
    import datasketch
    class CollisionLSH:
        def __init__(self,**kwargs): self.ids=[]
        def query(self,mh): return list(self.ids)
        def insert(self,key,mh): self.ids.append(key)
    monkeypatch.setattr(datasketch,'MinHashLSH',CollisionLSH)
    result=run([record(enc("' union select abcdefghijklmnop from table--")),
                record(enc('<script>alert(9876543210)</script>'),split='test')])['parameter_near']
    assert result['candidate_pairs_checked']==1
    assert result['matched_distinct_value_pairs']==0
