"""R1-FIX-01 regression tests: synthetic inputs only, no dataset build/audit."""
import csv
import hashlib
import json
from dataclasses import replace

import pytest

from sqlidata.rawhttp import parse_raw, compose_raw, build_raw
from sqlidata.schema import Sample, from_dict, read_jsonl
from sqlidata.dedup import dedup_and_cluster, content_key, norm_text
from sqlidata.split import split_samples, check_no_group_leak
from sqlidata.scrub import scrub


def sample(raw=None, **metadata):
    raw = raw or compose_raw('GET', '/item?id=1', [('Host', 'lab')])
    return Sample(source='httpparams', label=0, **parse_raw(raw), **metadata)


@pytest.mark.parametrize('newline', ['\r\n', '\n', '\r'])
@pytest.mark.parametrize('body', ['', 'a\nb', 'a\r\nb', 'a\rb\n\r\n', 'tiếng Việt\n'])
def test_parser_preserves_raw_body_and_length(newline, body):
    raw = newline.join(['POST /x?a=%0A&a=2 HTTP/1.1',
                        'Content-Type: text/plain',
                        'Content-Length: ' + str(len(body.encode())), '', '']) + body
    s = sample(raw)
    assert s.raw == raw and s.body == body
    assert s.query == [['a', '%0A'], ['a', '2']]
    s.validate(body_encoding='utf-8')


def test_parser_does_not_repair_or_truncate_bad_content_length():
    raw = 'POST / HTTP/1.1\nContent-Length: 1\n\nabc\ndef'
    s = sample(raw)
    assert s.raw == raw and s.body == 'abc\ndef'
    s.validate()
    with pytest.raises(ValueError, match='Content-Length/body'):
        s.validate(body_encoding='utf-8')


@pytest.mark.parametrize('constructor', [compose_raw, lambda m,t,h,b: build_raw(m,t,[],h,b)])
@pytest.mark.parametrize('body', ['', 'đ\r\nx\n'])
def test_builders_emit_single_correct_length(constructor, body):
    raw = constructor('POST', '/', [('Content-Length', '999'), ('content-length', '123')], body)
    assert raw.lower().count('content-length:') == 1
    assert parse_raw(raw)['headers']['content-length'] == str(len(body.encode()))
    assert parse_raw(raw)['body'] == body


def test_explicit_ml_parameters_exclude_path_and_metadata():
    s = sample(compose_raw('POST', '/UNION%20SELECT?q=%27&q=2', [
        ('Content-Type','application/x-www-form-urlencoded'), ('X-Input','chosen'),
        ('User-Agent','unselected'), ('Cookie','q=cookie; PHPSESSID=secret')], 'x=a%26b&x=2'))
    assert s.ml_parameters(['X-Input']) == [
        ('query','q','%27'), ('query','q','2'), ('form','x','a%26b'),
        ('form','x','2'), ('cookie','q','cookie'), ('header','x-input','chosen')]
    assert '/UNION%20SELECT' not in s.ml_values(['X-Input'])
    assert s.path in s.dedup_values()
    assert s.values() == ['%27', '2', 'x=a%26b&x=2', 'cookie']
    assert 'chosen' not in s.ml_values()
    assert ('header', 'x-input', 'chosen') in s.ml_parameters(['X-Input', 'x-input'])


def test_json_nested_parameter_leaves_and_unknown_body():
    s = sample(compose_raw('POST','/',[('Content-Type','application/json')],
        '{"a":["x",2,null,true],"b/c":{"~":"z"}}'))
    assert s.ml_parameters() == [('json','/a/0','x'), ('json','/a/1','2'),
        ('json','/a/2','null'), ('json','/a/3','true'), ('json','/b~1c/~0','z')]
    s = sample(compose_raw('POST','/',[('Content-Type','text/plain')],'outside'))
    assert s.ml_values() == [] and 'outside' in s.dedup_values()


@pytest.mark.parametrize('changes', [
    {'label':True}, {'label':2}, {'source':'unknown'}, {'label_tier':'unknown'},
    {'schema_version':'2'}, {'timestamp':12}, {'timestamp':''}, {'group_id':''},
    {'split':'validation'}, {'split':'train','label':-1},
    {'split':'other_attack','label':0}, {'split':'train','label_tier':'gold'},
    {'query':[['id',1]]}, {'cookies':{'x':1}}, {'headers':{'Host':'lab'}},
    {'id':'0'*40}, {'body':'changed'}, {'method':'get'}, {'attack_family':None},
])
def test_schema_rejects_invalid_records(changes):
    with pytest.raises(ValueError):
        replace(sample(), **changes).validate()


def test_schema_processed_and_legacy_record_validation(tmp_path):
    s = sample()
    s.validate()
    with pytest.raises(ValueError):
        s.validate(processed=True)
    replace(s, group_id='g1',split='train').validate(processed=True)
    record = dict(s.__dict__)
    record.pop('label_tier')
    assert from_dict(record).label_tier == 'auto'
    record['label'] = 99
    p = tmp_path/'bad.jsonl'
    p.write_text(json.dumps(record),encoding='utf-8')
    with pytest.raises(ValueError):
        read_jsonl(p)


def test_gold_rejected_before_dedup_and_split_without_mutation():
    gold = sample(label_tier='gold',group_id='g1')
    for operation in [split_samples, dedup_and_cluster]:
        with pytest.raises(ValueError, match='gold'):
            operation([gold])
        assert gold.split is None


def test_split_requires_group_and_checks_leakage():
    with pytest.raises(ValueError,match='group_id'):
        split_samples([sample()])
    with pytest.raises(ValueError,match='occurs'):
        check_no_group_leak([sample(group_id='same',split='train'),
                             sample(group_id='same',split='val')])


def test_split_synthetic_determinism_and_other_separation():
    def inputs():
        return [replace(sample(compose_raw('GET',f'/x?id={i}',[]),group_id=f'g{i}'),label=i%2)
                for i in range(30)] + [replace(sample(group_id='other'),label=-1)]
    a, other = split_samples(inputs())
    b, _ = split_samples(inputs())
    check_no_group_leak(a)
    assert [(s.id,s.split) for s in a] == [(s.id,s.split) for s in b]
    assert {s.split for s in a} == {'train','val','test'}
    assert len(other) == 1 and other[0].split == 'other_attack'


def test_scrub_lf_request_preserves_body():
    s = sample('POST /x HTTP/1.1\nContent-Type: text/plain\n\na\nb')
    out = scrub(s)
    assert out.body == s.body
    out.validate(body_encoding='utf-8')


def write_srbh(path, reverse=False):
    row = {'request_http_method':'GET','request_http_request':'/x?q=conflict',
           'request_cookie':'','request_content_type':'','request_body':'',
           '000 - Normal':'1','66 - SQL Injection':'0','310 - XSS':'0'}
    rows = [row, dict(row, **{'000 - Normal':'0','66 - SQL Injection':'1'}), row.copy()]
    rows += [dict(row,request_http_request=f'/x?q=normal{i}') for i in range(8)]
    if reverse:
        rows.reverse()
    with path.open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=row)
        writer.writeheader();writer.writerows(rows)


@pytest.mark.parametrize('reverse',[False,True])
@pytest.mark.parametrize('cap',[None,1])
def test_srbh_conflicts_survive_sampling_until_common_dedup(tmp_path, reverse, cap):
    from sqlidata.adapters import srbh2020
    path=tmp_path/'source.csv'; write_srbh(path,reverse)
    samples, report=srbh2020.load(path,caps={0:cap,1:cap},chunksize=2)
    conflict=[s for s in samples if s.query==[['q','conflict']]]
    assert {s.label for s in conflict} == {0,1}
    assert report['conflicting_keys']==1
    assert report['conflict_representatives_preserved']==2
    assert report['exact_dup_skipped']==1
    kept, dedup_report=dedup_and_cluster(conflict)
    assert kept==[] and dedup_report['label_conflict_removed']==2
    assert dedup_report['largest_cluster_share']==0


def test_srbh_sampling_reproducible_across_chunk_sizes(tmp_path):
    from sqlidata.adapters import srbh2020
    path=tmp_path/'source.csv';write_srbh(path)
    a,_=srbh2020.load(path,caps={0:2,1:1},chunksize=1)
    b,_=srbh2020.load(path,caps={0:2,1:1},chunksize=5)
    assert [(s.id,s.label) for s in a]==[(s.id,s.label) for s in b]
