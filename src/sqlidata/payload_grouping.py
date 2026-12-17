"""Non-mutating payload-grouping proposal. Never writes Samples or assigns splits.

Exact transport-decoded signatures are separate from DATA-02's lossy audit
normalization. SQL token signatures are heuristics, not a dialect parser or proof
of SQL equivalence. Label/source/dialect metadata are retained for review only.
"""
from __future__ import annotations
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import math
import re
from urllib.parse import unquote, unquote_plus

from .leakage_audit import Config, SENSITIVE, common_value, normalize

KEYWORDS = set('select union all from where and or not null is as into insert update delete drop table database values set sleep benchmark waitfor delay order by group having limit offset case when then else end cast convert concat chr char ascii substring count distinct like in exists between'.split())
TOKEN = re.compile(r'(?P<space>\s+)|(?P<exec>/\*[!+])|(?P<comment>/\*.*?\*/)|(?P<line>--(?=\s|$)[^\r\n]*)|(?P<quote>\x27(?:\x27\x27|\\.|[^\x27\\])*\x27|"(?:""|\\.|[^"\\])*"|`(?:``|[^`])*`)|(?P<number>\b(?:0x[\da-fA-F]+|\d+(?:\.\d+)?)\b)|(?P<word>[^\W\d]\w*)|(?P<punct>.)', re.S)


@dataclass(frozen=True)
class GroupingConfig:
    audit: Config = Config()
    frequent_fraction: float = 0.01
    frequent_floor: int = 20
    component_review_size: int = 200
    preserve_existing_groups: bool = True

    def validate(self):
        self.audit.validate()
        if not 0 < self.frequent_fraction <= 1 or self.frequent_floor < 1 or self.component_review_size < 2:
            raise ValueError('invalid grouping policy')


def decode_transport(value, location, layers=3):
    if not 0 <= layers <= 3:
        raise ValueError('invalid URL layer limit')
    decoder = unquote_plus if location in ('query','form') else unquote
    for _ in range(layers):
        decoded = decoder(value,encoding='utf-8',errors='strict')
        if decoded == value:
            break
        value = decoded
    return value


def token_signatures(text):
    """Keep quoted text/identifier case. Never strip executable/hint comments.

    Returns (lexical, literal-shape, SQL-like) or None for ambiguous quoting,
    executable comments, backslash escapes or unfinished block comments.
    """
    lexical, shape, words = [], [], []
    for match in TOKEN.finditer(text):
        kind, token = match.lastgroup, match.group()
        if kind in ('space','comment','line'):
            continue
        if kind == 'exec' or kind == 'punct' and (token in "'\"`$[]" or text.startswith('/*',match.start())):
            return None
        if kind == 'quote' and '\\' in token:
            return None  # escape semantics differ between SQL dialects
        if kind == 'word' and token.lower() in KEYWORDS:
            token = token.lower()
            words.append(token)
        lexical.append((kind,token))
        shape.append((kind,'#N' if kind=='number' else '#S' if kind=='quote' and token.startswith("'") else token))
    sql_like = len(set(words)) >= 2 and any(w in words for w in ('select','union','where','and','or','insert','update','delete','drop','sleep','waitfor'))
    return tuple(lexical), tuple(shape), sql_like


class Components:
    def __init__(self,n): self.parents=list(range(n))
    def find(self,i):
        while self.parents[i]!=i:
            self.parents[i]=self.parents[self.parents[i]];i=self.parents[i]
        return i
    def union(self,a,b):
        a,b=self.find(a),self.find(b)
        if a==b:return False
        self.parents[max(a,b)]=min(a,b)
        return True
    def groups(self):
        out=defaultdict(list)
        for i in range(len(self.parents)):out[self.find(i)].append(i)
        return list(out.values())


def index_parameters(samples, config=GroupingConfig()):
    config.validate()
    index=defaultdict(list);warnings=Counter()
    for i,s in enumerate(samples):
        s.validate()
        try: parameters=s.ml_parameters(config.audit.selected_headers)
        except (ValueError,RecursionError):
            from dataclasses import replace
            parameters=replace(s,body='',content_type='').ml_parameters(config.audit.selected_headers)
            warnings['unparseable_body_records']+=1
        for location,name,value in parameters:
            if SENSITIVE.search(name):
                warnings['sensitive_parameters_excluded']+=1;continue
            normalized=normalize(value,location,config.audit.url_layers)
            try: decoded=decode_transport(value,location,config.audit.url_layers)
            except UnicodeDecodeError:
                decoded=None;warnings['lossy_transport_decoding']+=1
            # Values remain in memory, never in report serialization.
            index[normalized].append((i,location,decoded))
    return dict(index),dict(warnings)


def near_pairs(index, config=Config()):
    """Reproduce DATA-02 candidates, including its explicit budget/limitations."""
    from datasketch import MinHash, MinHashLSH
    config.validate()
    texts=sorted(v for v in index if len(v)>=config.near_min_length and not common_value(v))
    lsh=MinHashLSH(threshold=config.near_threshold,num_perm=config.num_perm)
    shingles=[];edges=[];checked=0;truncated=False
    for i,text in enumerate(texts):
        grams={text[j:j+config.shingle] for j in range(len(text)-config.shingle+1)}
        mh=MinHash(num_perm=config.num_perm,seed=config.seed)
        mh.update_batch([g.encode('utf-8','surrogatepass') for g in sorted(grams)])
        for j in sorted(map(int,lsh.query(mh))):
            if checked>=config.max_candidates:truncated=True;break
            checked+=1;other=shingles[j]
            score=len(grams & other)/len(grams | other)
            if score>=config.near_threshold and len({o[0] for o in index[text]}|{o[0] for o in index[texts[j]]})>=2:
                edges.append((texts[j],text,score))
        if truncated:break
        shingles.append(grams);lsh.insert(str(i),mh)
    return edges,{'eligible_values':len(texts),'candidates_checked':checked,'budget_truncated':truncated,'exhaustive':False}


def eligible_values(index,n,config):
    limit=max(config.frequent_floor,math.ceil(n*config.frequent_fraction))
    eligible=set();reasons=Counter()
    for value,occ in index.items():
        if common_value(value):reasons['short_numeric_name_or_common']+=1
        elif len({o[0] for o in occ})>limit:reasons['frequent']+=1
        elif '\ufffd' in value or any(o[2] is None for o in occ):reasons['lossy_decode']+=1
        else:eligible.add(value)
    return eligible,dict(reasons),limit


def relation(left,right,eligible=True):
    """Priority: exact decoded, lexical, literal shape; else manual review.

    Every pair of decoded forms must support a relation. Lossy audit equality
    alone never authorizes a grouping edge.
    """
    if not eligible:return 'common_or_frequent_review'
    a={o[2] for o in left};b={o[2] for o in right}
    if None in a|b:return 'normalization_ambiguity_review'
    if len(a|b)==1:return 'transport_exact'
    sig=[token_signatures(v) for v in sorted(a|b)]
    if any(s is None for s in sig):return 'unresolved_fragment_review'
    if not all(s[2] for s in sig):return 'insufficient_sql_structure_review'
    if len({s[0] for s in sig})==1:return 'whitespace_comment_tokens'
    if len({s[1] for s in sig})==1:return 'literal_structure_variant'
    return 'different_structure_review'


ACCEPTED={'transport_exact','whitespace_comment_tokens','literal_structure_variant'}


@dataclass
class GroupingPlan:
    group_by_record: list[str]
    components: list[dict]
    summary: dict


def propose_groups(samples, index=None, edges=None, config=GroupingConfig(), dialects=None):
    """Return an advisory sidecar; do not mutate Sample, label, group or split.

    dialects is explicit per-record metadata, default unknown (no DBMS guessing).
    Existing groups are retained by default. Direct-edge and bridge diagnostics
    are retained even when a conflict/component needs human review.
    """
    config.validate()
    for s in samples:
        s.validate()
        if s.label_tier=='gold':raise ValueError('gold needs an independent review workflow')
    dialects=['unknown']*len(samples) if dialects is None else list(dialects)
    if len(dialects)!=len(samples) or any(not isinstance(d,str) or not d for d in dialects):
        raise ValueError('invalid dialect metadata')
    if index is None:index,_=index_parameters(samples,config)
    eligible,excluded,limit=eligible_values(index,len(samples),config)
    if edges is None:edges,_=near_pairs(index,config.audit)
    uf=Components(len(samples));rules=Counter();merges=Counter();direct=set();review=Counter()
    old=defaultdict(list)
    if config.preserve_existing_groups:
        for i,s in enumerate(samples):
            if s.group_id:old[s.group_id].append(i)
        for ids in old.values():
            for i in ids[1:]:uf.union(ids[0],i)
    old_count=len(uf.groups())

    def connect(ids,rule):
        ids=sorted(set(ids))
        if len(ids)<2:return
        rules[rule]+=1
        # Star edges are evidence links, not all-pairs equivalence claims.
        for j in ids[1:]:
            direct.add((ids[0],j))
            if uf.union(ids[0],j):merges[rule]+=1

    raw=defaultdict(list)
    for i,s in enumerate(samples):raw[s.raw].append(i)
    for ids in raw.values():connect(ids,'raw_identity')

    # Exact and lexical buckets operate on strict transport decoded forms, not
    # lowercased/NFKC audit keys. Both exclude common/frequent audit values.
    decoded_buckets=defaultdict(list);lexical_buckets=defaultdict(list)
    for key in sorted(eligible):
        for i,location,decoded in index[key]:
            decoded_buckets[decoded].append(i)
            sig=token_signatures(decoded)
            if sig is not None and sig[2]:lexical_buckets[sig[0]].append(i)
    for ids in decoded_buckets.values():connect(ids,'transport_exact')
    frequent_lexical={sig for sig,ids in lexical_buckets.items() if len(set(ids))>limit}
    for ids in lexical_buckets.values():
        if len(set(ids))>limit:
            review['frequent_lexical_signature']+=1;continue
        if len({dialects[i] for i in ids}-{'unknown'})>1:
            review['declared_dialect_conflict']+=1;continue
        connect(ids,'whitespace_comment_tokens')
    near_rules={}
    for a,b,score in edges:
        rule=relation(index[a],index[b],a in eligible and b in eligible)
        ids={o[0] for o in index[a]}|{o[0] for o in index[b]}
        if rule=='whitespace_comment_tokens' and any(
                (sig:=token_signatures(o[2])) is not None and sig[0] in frequent_lexical
                for o in index[a]+index[b] if o[2] is not None):
            rule='frequent_lexical_signature_review'
        if rule in ACCEPTED and rule!='transport_exact' and len({dialects[i] for i in ids}-{'unknown'})>1:
            rule='declared_dialect_conflict_review'
        near_rules[(a,b)]=rule
        if rule in ACCEPTED:connect(ids,rule)
        else:review[rule]+=1
    edge_counts=Counter(uf.find(a) for a,b in direct)
    components=[];mapping=['']*len(samples)
    for ids in uf.groups():
        stable='\n'.join(sorted(s.source+':'+s.id for i in ids for s in [samples[i]]))
        gid='pg'+hashlib.sha256(stable.encode()).hexdigest()[:16]
        labels=sorted({samples[i].label for i in ids});sources=sorted({samples[i].source for i in ids})
        ds=sorted({dialects[i] for i in ids});flags=[]
        if len(labels)>1:flags.append('label_context_conflict')
        if len(ds)>1:flags.append('dialect_mixture_or_unknown')
        if len(ids)>config.component_review_size:flags.append('large_component')
        internal_edges=edge_counts[uf.find(ids[0])] if len(ids)>1 else 0
        # Detect transitive linkage without O(n^2) payload comparisons. Existing
        # groups are not complete evidence graphs and are reported separately.
        potential=len(ids)*(len(ids)-1)//2
        if internal_edges and internal_edges<potential:flags.append('transitive_linkage_review')
        for i in ids:mapping[i]=gid
        components.append({'group_id':gid,'record_indices':ids,'labels':labels,'sources':sources,
                           'dialects':ds,'review_flags':flags})
    cross=[];moves=0;transitions=Counter()
    rank={'train':0,'val':1,'test':2}
    for comp in components:
        counts=Counter(samples[i].split for i in comp['record_indices'])
        main={sp:n for sp,n in counts.items() if sp in rank}
        if len(main)>1:
            cross.append(comp)
            # Lower bound / explicit majority simulation only, not a 60/20/20
            # stratified resplit. It never updates samples or exports new data.
            target=min(main,key=lambda sp:(-main[sp],rank[sp]))
            for sp,n in main.items():
                if sp!=target:moves+=n;transitions[sp+'->'+target]+=n
    summary={'records':len(samples),'existing_components':old_count,'proposed_components':len(components),
             'rules_evidence_groups_or_pairs':dict(rules),'new_union_operations':dict(merges),
             'excluded_value_counts':excluded,'frequency_limit_records':limit,
             'review_edge_counts':dict(review),'conflicting_label_components':sum(len(c['labels'])>1 for c in components),
             'review_flag_components':dict(Counter(flag for c in components for flag in c['review_flags'])),
             'largest_component':max((len(c['record_indices']) for c in components),default=0),
             'components_spanning_main_splits':len(cross),
             'main_records_in_spanning_components':sum(sum(samples[i].split in rank for i in c['record_indices']) for c in cross),
             'minimum_main_split_moves_majority_simulation':moves,'majority_simulated_transitions':dict(transitions),
             'labels_changed':0,'records_removed':0,'actual_split_changes':0}
    # In-memory relation map permits review of all audited pairs. Do not export
    # it: its keys contain payloads. Public summary is content-free.
    plan=GroupingPlan(mapping,components,summary)
    return plan,near_rules
