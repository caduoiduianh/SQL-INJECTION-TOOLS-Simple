"""Reproduce DATA-02 near pairs and simulate grouping, with no Sample writes."""
from __future__ import annotations
import argparse
from collections import Counter,defaultdict
from dataclasses import asdict
import difflib
import html
import json
import os
from pathlib import Path
import re
import statistics
import tempfile
import unicodedata

from .leakage_audit import Config, load_entries, safe_output
from .payload_grouping import GroupingConfig,index_parameters,near_pairs,propose_groups,token_signatures,ACCEPTED,Components
from .schema import sha256_file


def review(entries, config=GroupingConfig()):
    samples=[s for s,_ in entries]
    index,warnings=index_parameters(samples,config)
    edges,search=near_pairs(index,config.audit)
    plan,rules=propose_groups(samples,index,edges,config)
    cohort=[];ids=set();values=set();split_pairs=Counter();label_contexts=Counter()
    similarity_bins=Counter();differences=Counter();routes=Counter();resolution=Counter()
    old_handled=new_handled=0;multi_template_pairs=0;normalization_sensitive=0
    multiset_bins=Counter();length_bins=Counter();set_one=frequency_disagreement=0
    risk_uf=Components(len(samples))
    inherited=defaultdict(list)
    for i,s in enumerate(samples):
        inherited[s.group_id or f'record-{i}'].append(i)
    for members in inherited.values():
        for i in members[1:]:risk_uf.union(members[0],i)
    for a,b,_ in edges:
        members=sorted({o[0] for o in index[a]+index[b]})
        for i in members[1:]:risk_uf.union(members[0],i)
    template=lambda i:(samples[i].method,samples[i].path,samples[i].content_type,
                       tuple((loc,name) for loc,name,_ in samples[i].ml_parameters(config.audit.selected_headers)))
    templates={i:template(i) for i in range(len(samples))}
    for a,b,score in edges:
        left={o[0] for o in index[a]};right={o[0] for o in index[b]}
        pairs={tuple(sorted((samples[i].split,samples[j].split))) for i in left for j in right if samples[i].split!=samples[j].split}
        if not pairs:continue
        cohort.append((a,b,score));ids.update(left|right);values.update((a,b))
        split_pairs.update(' / '.join(pair) for pair in pairs)
        label_contexts[','.join(map(str,sorted({samples[i].label for i in left|right})))]+=1
        ca=Counter(a[j:j+5] for j in range(len(a)-4));cb=Counter(b[j:j+5] for j in range(len(b)-4))
        multiset=sum((ca & cb).values())/sum((ca | cb).values())
        multiset_bins['<0.50' if multiset<.5 else '0.50-<0.90' if multiset<.9 else '0.90-1.00']+=1
        ratio=min(len(a),len(b))/max(len(a),len(b))
        length_bins['<0.50' if ratio<.5 else '0.50-<0.90' if ratio<.9 else '0.90-1.00']+=1
        set_one+=score==1.0
        frequency_disagreement+=score==1.0 and multiset<.9
        similarity_bins['0.90-<0.95' if score<.95 else '0.95-<0.99' if score<.99 else '0.99-1.00']+=1
        routes[rules[(a,b)]]+=1
        current={samples[i].group_id for i in left|right}
        proposed={plan.group_by_record[i] for i in left|right}
        old_handled+=len(current)==1 and None not in current
        new_handled+=len(proposed)==1
        resolution['direct_rule' if rules[(a,b)] in ACCEPTED else 'indirect_component' if len(proposed)==1 else 'unresolved']+=1
        multi_template_pairs+=len({templates[i] for i in left|right})>1
        decoded={o[2] for o in index[a]+index[b] if o[2] is not None}
        if any(unicodedata.normalize('NFKC',v)!=v or html.unescape(v)!=v for v in decoded):normalization_sensitive+=1
        # These are difference diagnostics only, not SQL labels or join rules.
        if re.sub(r'\d+','#N',a)==re.sub(r'\d+','#N',b):differences['numeric_only']+=1
        if re.sub(r'\s+',' ',a)==re.sub(r'\s+',' ',b):differences['whitespace_only']+=1
        sa,sb=token_signatures(a),token_signatures(b)
        if sa and sb:
            if sa[0]==sb[0]:differences['same_lexical_tokens']+=1
            elif sa[1]==sb[1]:differences['same_literal_shape']+=1
        if max(len(a),len(b))<=2000:
            edit_flags=set()
            for tag,i,j,k,l in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
                if tag=='equal':continue
                changed=a[i:j]+b[k:l]
                if any(c.isspace() for c in changed):edit_flags.add('edit_contains_whitespace')
                if any(c.isdigit() for c in changed):edit_flags.add('edit_contains_digit')
                if any(c.isalpha() for c in changed):edit_flags.add('edit_contains_letter')
                if any(not c.isalnum() and not c.isspace() for c in changed):edit_flags.add('edit_contains_punctuation')
            differences.update(edit_flags)
        else:differences['diff_character_budget_skipped']+=1
    scores=sorted(e[2] for e in cohort)
    # Frequency of family members across templates, without exposing field names.
    changed_components=[]
    for c in plan.components:
        old={samples[i].group_id or f'record-{i}' for i in c['record_indices']}
        if len(old)>1:changed_components.append(c)
    normalization_collision_groups=0
    for key,occ in index.items():
        if len({o[0] for o in occ})>1 and len({o[2] for o in occ})>1:
            normalization_collision_groups+=1
    risk_components=risk_uf.groups();risk_moves=0;risk_spanning=0
    for members in risk_components:
        counts=Counter(samples[i].split for i in members if samples[i].split in ('train','val','test'))
        if len(counts)>1:
            risk_spanning+=1;risk_moves+=sum(counts.values())-max(counts.values())
    original_conflicts=sum(len({samples[i].label for i in members})>1 for members in inherited.values())
    opaque_rows=[]
    for n,(a,b,score) in enumerate(cohort,1):
        members=sorted({o[0] for o in index[a]+index[b]})
        opaque_rows.append({'pair':f'near-{n:04d}','jaccard':round(score,8),'rule':rules[(a,b)],
                            'same_proposed_component':len({plan.group_by_record[i] for i in members})==1,
                            'references':[entries[i][1] for i in members]})
    return {'configuration':asdict(config),'records':len(samples),'sources':dict(Counter(s.source for s in samples)),
            'cohort':{'pairs':len(cohort),'requests':len(ids),'distinct_normalized_values':len(values),
                      'split_pairs':dict(split_pairs),'request_label_contexts':dict(label_contexts),
                      'similarity_bins':dict(similarity_bins),
                      'jaccard':{'min':min(scores,default=0),'median':statistics.median(scores) if scores else 0,
                                 'p90':scores[int(.9*(len(scores)-1))] if scores else 0,'max':max(scores,default=0)},
                      'difference_diagnostics':dict(differences),'multiset_jaccard_bins':dict(multiset_bins),
                      'length_ratio_bins':dict(length_bins),'set_jaccard_equal_one_pairs':set_one,
                      'set_one_but_multiset_below_0_90_pairs':frequency_disagreement,
                      'direct_rule_counts':dict(routes),
                      'resolution_counts':dict(resolution),'covered_by_existing_groups':old_handled,
                      'covered_by_proposed_components':new_handled,
                      'remaining_pairs_between_proposed_components':len(cohort)-new_handled,
                      'pairs_across_different_http_templates':multi_template_pairs,
                      'individual_values_in_multiple_http_templates':sum(len({templates[o[0]] for o in index[v]})>1 for v in values),
                      'normalization_sensitive_pairs':normalization_sensitive,
                      'normalization_collision_groups_all_values':normalization_collision_groups,
                      'confirmed_semantic_sql_equivalence_pairs':None,
                      'confirmed_normalization_false_positive_pairs':None},
            'search':search,'extraction_warnings':warnings,'grouping_simulation':plan.summary,
            'inherited_label_conflict_components':original_conflicts,
            'precautionary_all_near_simulation':{'components':len(risk_components),
                'largest_component':max(map(len,risk_components),default=0),
                'spanning_main_split_components':risk_spanning,
                'minimum_main_split_moves':risk_moves,'cross_split_pairs_connected':len(cohort),
                'label_conflict_components':sum(len({samples[i].label for i in ids})>1 for ids in risk_components),
                'applied':False,'semantic_equivalence_claimed':False},
            'changed_component_count':len(changed_components),
            'changed_components_in_multiple_templates':sum(len({templates[i] for i in c['record_indices']})>1 for c in changed_components),
            'dialects':{'unknown':len(samples)},
            'pair_reviews':opaque_rows,
            'component_sidecar':[{'proposal_group':c['group_id'],'references':[entries[i][1] for i in c['record_indices']],
                                 'labels':c['labels'],'sources':c['sources'],'dialects':c['dialects'],
                                 'review_flags':c['review_flags']} for c in changed_components]}


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input-dir',action='append',required=True)
    ap.add_argument('--baseline',required=True)
    ap.add_argument('--output',required=True)
    a=ap.parse_args(argv)
    try:
        output=safe_output(a.output,a.input_dir)
        if output==Path(a.baseline).resolve():raise ValueError('cannot overwrite baseline')
        baseline=json.loads(Path(a.baseline).read_text(encoding='utf-8'))
        entries,files=load_entries(a.input_dir)
        old={str(Path(f['path']).resolve()):f['sha256'] for f in baseline['input_files']}
        if {f['path']:f['sha256'] for f in files}!=old:raise ValueError('input does not match DATA-02')
        settings=dict(baseline['configuration']);settings['selected_headers']=tuple(settings['selected_headers'])
        result=review(entries,GroupingConfig(audit=Config(**settings)))
        if result['cohort']['pairs']!=baseline['parameter_near']['cross_split_value_pairs'] or result['cohort']['requests']!=baseline['parameter_near']['cross_split_records']:
            raise ValueError('cohort reproduction mismatch')
        if any(sha256_file(f['path'])!=f['sha256'] for f in files):raise ValueError('input changed')
        result['input_files']=files;result['input_integrity']='unchanged'
        temp=None
        try:
            with tempfile.NamedTemporaryFile('w',encoding='utf-8',dir=output.parent,prefix='.near-review-',delete=False) as f:
                temp=Path(f.name);json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
            os.replace(temp,output)
        finally:
            if temp is not None and temp.exists():temp.unlink()
    except (ValueError,OSError,KeyError,TypeError):
        ap.exit(2,'Review failed: invalid input, baseline, output or reproduction; no payload details emitted.\n')
    print(f'Review complete: {result["cohort"]["pairs"]} pairs; simulation only; input unchanged.')


if __name__=='__main__':main()
