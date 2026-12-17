"""Grouping tests on synthetic payloads; original samples never mutate."""
from dataclasses import replace
import json
import pytest
from sqlidata.rawhttp import compose_raw,parse_raw,enc
from sqlidata.schema import Sample,to_jsonl_line
from sqlidata.leakage_audit import Config
from sqlidata.payload_grouping import GroupingConfig,propose_groups,index_parameters,token_signatures,decode_transport
from sqlidata.near_review import review

PAYLOAD="SELECT customer_name FROM customers WHERE account_id=12345"


def sample(value=PAYLOAD,location='query',path='/a',label=1,split='train',source='httpparams'):
    h=[];body='';target=path
    if location=='query':target+='?q='+enc(value)
    elif location=='form':h=[('Content-Type','application/x-www-form-urlencoded')];body='q='+enc(value)
    elif location=='json':h=[('Content-Type','application/json')];body=json.dumps({'q':value})
    elif location=='cookie':h=[('Cookie','q='+enc(value))]
    elif location=='header':h=[('X-Input',value)]
    return Sample(source=source,label=label,split=split,**parse_raw(compose_raw('POST' if body else 'GET',target,h,body)))


def plan(records,config=GroupingConfig(),**kwargs):
    return propose_groups(records,edges=[],config=config,**kwargs)[0]


@pytest.mark.parametrize('location',['query','form','json','cookie','header'])
def test_same_payload_across_locations(location):
    records=[sample(),sample(location=location,path='/other',split='test')]
    p=plan(records,GroupingConfig(audit=Config(selected_headers=('x-input',))))
    assert len(set(p.group_by_record))==1


def test_url_encoding_layers():
    records=[sample(),sample(location='json',value=enc(enc(PAYLOAD)),split='val')]
    assert len(set(plan(records).group_by_record))==1
    assert decode_transport('%252527','query')=="'"
    assert decode_transport('%25252527','query')=='%27'


@pytest.mark.parametrize('variant',[
    'SELECT  customer_name\t FROM customers\nWHERE account_id=12345',
    'SELECT customer_name /* ordinary comment */ FROM customers WHERE account_id=12345',
    'SELECT customer_name -- comment\n FROM customers WHERE account_id=12345',
])
def test_whitespace_comments(variant):
    p=plan([sample(),sample(value=variant,path='/other')])
    assert len(set(p.group_by_record))==1
    assert p.summary['rules_evidence_groups_or_pairs']['whitespace_comment_tokens']==1


@pytest.mark.parametrize('value',['1','12345678901234567890','José García','Nguyễn Văn Long','en'])
def test_common_values_do_not_join(value):
    assert len(set(plan([sample(value=value),sample(value=value,path='/other')]).group_by_record))==2


def test_frequency_guard():
    records=[sample(path=f'/r{i}') for i in range(21)]
    p=plan(records)
    assert len(set(p.group_by_record))==21
    assert p.summary['excluded_value_counts']['frequent']==1


def test_labels_sources_preserved_and_conflict_reported():
    records=[sample(label=0),sample(path='/other',label=1,source='csic2010')]
    before=[to_jsonl_line(s) for s in records]
    p=plan(records)
    assert len(set(p.group_by_record))==1
    assert p.components[0]['labels']==[0,1]
    assert p.components[0]['sources']==['csic2010','httpparams']
    assert p.summary['conflicting_label_components']==1
    assert before==[to_jsonl_line(s) for s in records]


def test_unicode_preserved_without_nfkc_merging():
    text="SELECT 'Tiếng Việt' FROM records"
    assert len(set(plan([sample(value=text),sample(value=text,path='/other')]).group_by_record))==1
    a="SELECT 'ＡＢＣ' FROM records";b="SELECT 'ABC' FROM records"
    assert len(set(plan([sample(value=a),sample(value=b,path='/other')]).group_by_record))==2


def test_quoted_literal_case_not_folded():
    a="SELECT 'ADMIN' FROM records";b="SELECT 'admin' FROM records"
    assert len(set(plan([sample(value=a),sample(value=b,path='/other')]).group_by_record))==2


def test_spaces_inside_literals_not_discarded():
    a="SELECT 'a b' FROM records";b="SELECT 'a  b' FROM records"
    assert len(set(plan([sample(value=a),sample(value=b,path='/other')]).group_by_record))==2


def test_executable_comment_not_removed():
    assert token_signatures('SELECT /*!50000 SQL_NO_CACHE */ a FROM b') is None
    assert token_signatures('SELECT /*+ hint */ a FROM b') is None
    assert token_signatures('SELECT /* unfinished') is None
    assert token_signatures('SELECT "unterminated') is None
    assert token_signatures("SELECT 'a\\\\b' FROM records") is None


def test_split_token_comment_not_joined():
    assert token_signatures('UN/**/ION SELECT a FROM b')[0]!=token_signatures('UNION SELECT a FROM b')[0]


def test_dialect_metadata_and_lexical_conflict():
    records=[sample(),sample(value=PAYLOAD.replace(' FROM','  FROM'),path='/other')]
    p=plan(records,dialects=['mysql','postgresql'])
    assert len(set(p.group_by_record))==2
    assert p.summary['review_edge_counts']['declared_dialect_conflict']==1
    assert sorted(d for c in p.components for d in c['dialects'])==['mysql','postgresql']


def test_bridge_through_two_different_parameters_flagged():
    a=sample();c=sample(value=PAYLOAD.replace('customers','orders'),path='/c',split='test')
    raw=compose_raw('GET','/b?q='+enc(PAYLOAD)+'&r='+enc(PAYLOAD.replace('customers','orders')),[])
    b=Sample(source='httpparams',label=1,split='val',**parse_raw(raw))
    records=[a,b,c];before=[to_jsonl_line(s) for s in records]
    p=plan(records)
    assert len(set(p.group_by_record))==1
    assert 'transitive_linkage_review' in p.components[0]['review_flags']
    assert p.summary['minimum_main_split_moves_majority_simulation']==2
    assert before==[to_jsonl_line(s) for s in records]


def test_existing_groups_are_not_broken():
    records=[replace(sample(value='1'),group_id='old'),replace(sample(value='2',path='/b'),group_id='old')]
    assert len(set(plan(records).group_by_record))==1


def test_gold_rejected():
    with pytest.raises(ValueError,match='gold'):plan([replace(sample(),label_tier='gold')])


def test_order_independent_group_identity():
    records=[sample(),sample(path='/b'),sample(value='no link',path='/c')]
    a=plan(records);b=plan(list(reversed(records)))
    assert a.group_by_record==list(reversed(b.group_by_record))


def test_review_export_has_no_payload_or_secret():
    secret='SECRET_NEVER_EXPORT_123456'
    records=[sample(value=secret),sample(value=secret,path='/b',split='test')]
    r=review([(s,f'fixture:{i}') for i,s in enumerate(records)])
    assert secret not in json.dumps(r)
    assert 'references' in json.dumps(r)


def test_near_numeric_variant_only_simulated():
    from sqlidata.payload_grouping import near_pairs
    a=PAYLOAD+' '+ ' '.join(f'col_{i}' for i in range(40))
    records=[sample(value=a),sample(value=a.replace('12345','12346'),path='/other',split='test')]
    index,_=index_parameters(records)
    edges,_=near_pairs(index)
    p,rules=propose_groups(records,index,edges)
    assert list(rules.values())==['literal_structure_variant']
    assert len(set(p.group_by_record))==1
    assert records[0].split=='train' and records[1].split=='test'

@pytest.mark.parametrize('text',["SELECT $$a  b$$ FROM records", 'SELECT [a  b] FROM records'])
def test_unsupported_dialect_quoting_requires_review(text):
    assert token_signatures(text) is None


def test_precautionary_scenario_is_only_sidecar():
    a=PAYLOAD+' '+ ' '.join(f'col_{i}' for i in range(40))
    records=[sample(value=a),sample(value=a.replace('12345','12346'),path='/other',split='test')]
    original=[to_jsonl_line(s) for s in records]
    r=review([(s,f'fixture:{i}') for i,s in enumerate(records)])
    assert r['precautionary_all_near_simulation']['cross_split_pairs_connected']==1
    assert r['precautionary_all_near_simulation']['minimum_main_split_moves']==1
    assert r['precautionary_all_near_simulation']['applied'] is False
    assert r['precautionary_all_near_simulation']['semantic_equivalence_claimed'] is False
    assert original==[to_jsonl_line(s) for s in records]


def test_no_label_or_split_in_rule_selection():
    a=PAYLOAD+' '+ ' '.join(f'col_{i}' for i in range(40))
    one=[sample(value=a),sample(value=a.replace('12345','12346'),path='/other',split='test')]
    two=[replace(s,label=1-s.label,split='val') for s in one]
    assert propose_groups(one)[0].group_by_record==propose_groups(two)[0].group_by_record


def test_invalid_dialect_metadata_rejected():
    with pytest.raises(ValueError):plan([sample()],dialects=[])


def test_review_cli_rejects_changed_baseline_without_payload_output(tmp_path,capsys):
    from sqlidata.near_review import main
    from sqlidata.schema import sha256_file
    inputs=tmp_path/'input';inputs.mkdir()
    file=inputs/'train.jsonl';file.write_text(to_jsonl_line(sample())+'\n',encoding='utf-8')
    baseline=tmp_path/'baseline.json'
    baseline.write_text(json.dumps({'input_files':[{'path':str(file.resolve()),'sha256':'invalid'}]}),encoding='utf-8')
    before=file.read_bytes();out=tmp_path/'out.json'
    with pytest.raises(SystemExit):main(['--input-dir',str(inputs),'--baseline',str(baseline),'--output',str(out)])
    assert file.read_bytes()==before and not out.exists()
    assert PAYLOAD not in capsys.readouterr().err

def test_set_similarity_one_can_hide_repetition_difference():
    phrase='SELECT value FROM table WHERE flag=1 '
    records=[sample(value=phrase*3),sample(value=phrase*6,path='/other',split='test')]
    r=review([(s,f'fixture:{i}') for i,s in enumerate(records)])
    assert r['cohort']['pairs']==1
    assert r['cohort']['set_jaccard_equal_one_pairs']==1
    assert r['cohort']['set_one_but_multiset_below_0_90_pairs']==1
    assert r['cohort']['direct_rule_counts']=={'different_structure_review':1}


def test_review_cli_success_preserves_dataset_and_baseline(tmp_path):
    from sqlidata.near_review import main
    from sqlidata.leakage_audit import main as audit_main
    inputs=tmp_path/'input';inputs.mkdir()
    for split,s in [('train',sample()),('test',sample(path='/other',split='test'))]:
        (inputs/(split+'.jsonl')).write_text(to_jsonl_line(s)+'\n',encoding='utf-8')
    baseline=tmp_path/'baseline.json';out=tmp_path/'review.json'
    audit_main(['--input-dir',str(inputs),'--output',str(baseline)])
    before={p:p.read_bytes() for p in [baseline,*inputs.iterdir()]}
    main(['--input-dir',str(inputs),'--baseline',str(baseline),'--output',str(out)])
    assert json.loads(out.read_text())['input_integrity']=='unchanged'
    assert all(p.read_bytes()==data for p,data in before.items())
