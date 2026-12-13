"""Post hoc overlap and source influence audit. No outcome-dependent refitting.

Each resampled source contributes all its series. Source order follows first appearance
in Fig2_paired.csv. Bootstrap draws are checked by bootstrap/generate_draws.py.
"""
import csv
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean
from math import fsum

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'generated'
OUT.mkdir(exist_ok=True)

def load(name):
    return json.loads((ROOT / 'inputs' / 'training' / (name + '.json')).read_text())

def rows(name):
    with (ROOT / 'data' / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def save(name, records):
    with (OUT / ('robustness_' + name + '.csv')).open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, list(records[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)

def ci(vals):
    a = sorted(vals)
    def q(p):
        x = p * (len(a)-1)
        i = int(x)
        return a[i] + (x-i)*(a[i+1]-a[i])
    return q(.025), q(.975)

def main():
    groups = load('holdouts')['groups']
    source = {k:r['source'] for k,r in groups.items()}
    fit = {r['state_id']:r for ds,rs in load('training_rows').items() for r in rs}
    fit_sources = {r['source_component'] for r in fit.values()}
    val = {i:r for rs in load('validation_rows').values() for i,r in rs.items()}
    x = load('encoded_inputs')
    ids = {i:g for g,d in groups.items() for i in d['states']}
    index = {k.casefold():s for s,aliases in load('source_index').items() for k in aliases}
    links = {}
    for i,r in val.items():
        found = {index.get(k.casefold()) for k in r['source_ids']} - {None}
        if i in ids:
            found.add(source[ids[i]])
        assert len(found) <= 1
        links[i] = next(iter(found), '')
    val_sources = set(links.values()) - {''}
    assert len(val)==48 and sum(s in fit_sources for s in links.values())==47
    choices = defaultdict(dict)
    for r in rows('selection_by_series'):
        if r['cohort']=='main':
            choices[r['series']][r['code']] = r
    detail = []
    for r in rows('conditions'):
        if r['cohort']!='main':
            continue
        i,g = r['condition'],r['series']
        assert ids[i] == g
        obs = [float(r[k]) for k in ('yield_strength_MPa','elongation_pct') if r[k]]
        v = val.get(i)
        if v:
            assert v['measurements']==obs
        role = 'start' if i==choices[g]['R0']['start'] else 'first_trial' if i==choices[g]['R0']['first'] else 'candidate'
        assert role == r['role']
        detail.append(dict(series=g, condition=i, role=role, source=source[g],
            early_fit_source=int(source[g] in fit_sources), early_selection_source=int(source[g] in val_sources),
            early_fit_id=int(i in fit), early_fit_outcome_match=int(fit[i]['measurements']==obs) if i in fit else '',
            early_selection_id=int(v is not None), early_selection_outcome_match=int(v['measurements']==obs) if v else '',
            early_selection_input_match=int(v['features']==x[i]) if v else ''))
    matched = [r for r in detail if r['early_selection_id']]
    assert len(detail)==254 and len(matched)==39 and len({r['series'] for r in matched})==21
    assert sum(r['early_selection_input_match'] for r in matched)==38
    assert Counter(r['role'] for r in matched)==dict(candidate=32, first_trial=6, start=1)
    assert sum(s in val_sources for s in source.values())==22 and len(val_sources&set(source.values()))==18
    save('overlap', detail)
    print('Prior fitting: ID, ID and outcomes, series by source, sources:',
          sum(r['early_fit_id'] for r in detail),sum(r['early_fit_outcome_match'] or 0 for r in detail),
          sum(s in fit_sources for s in source.values()),len(fit_sources&set(source.values())))
    print('Prior selection: 39 shared conditions, 38 identical inputs, 22 series from 18 shared sources.')
    order = list(dict.fromkeys(r['source'] for r in rows('Fig2_paired')))
    assert set(order)==set(source.values()) and set(groups)==set(choices)
    def pair(g,a,b,m):
        return (float(choices[g][a][m])-float(choices[g][b][m])) * (100 if m=='hit' else 1)
    gains = {g:pair(g,'R11','R0','cumulative_gain') for g in choices}
    impact = {s:fsum(gains[g] for g in choices if source[g]==s) for s in order}
    largest = max(order,key=lambda s:abs(impact[s]))
    independent = set(choices) - {g for g,s in source.items() if s in fit_sources | val_sources}
    omit = {g for g,s in source.items() if s!=largest}
    assert set(choices)-omit=={'Borg/05'} and len(independent)==18
    print('Largest source gain, total and share:',impact[largest],fsum(gains.values()),impact[largest]/fsum(gains.values()))
    save('series',[dict(series=g,source=source[g],conditions=len(groups[g]['states']),
           early_fit_source=int(source[g] in fit_sources),early_selection_source=int(source[g] in val_sources),
           no_early_overlap=int(g in independent),largest_contributor=int(g not in omit),
           matched_literature=choices[g]['R11']['matched'],score_difference=gains[g],
           hit_difference_pp=pair(g,'R11','R0','hit'),net_score_share_pct=100*gains[g]/fsum(gains.values()))
           for g in sorted(choices)])
    summaries, paired = [], []
    for name,mask in [('all',set(choices)),('no_early_overlap',independent),('omit_largest',omit),
                      ('both',independent & omit)]:
        gs = sorted(mask)
        ss = [s for s in order if s in {source[g] for g in gs}]
        n = len(ss)
        with gzip.open(ROOT/'inputs'/'bootstrap'/f'source_indices_{n}.csv.gz','rt') as f:
            draws = [list(map(int,d)) for d in csv.reader(f)]
        assert len(draws)==2000 and all(len(d)==n for d in draws)
        header = dict(subset=name,series=len(gs),sources=n,conditions=sum(len(groups[g]['states']) for g in gs))
        for a in ['R0','R5','R11','pure','R4','random']:
            hits = fsum(float(choices[g][a]['hit']) for g in gs)
            summaries.append(dict(**header,code=a,hits=hits,hit_rate_pct=100*hits/len(gs),
                mean_gain=fmean(float(choices[g][a]['cumulative_gain']) for g in gs)))
        counts = [sum(source[g]==s for g in gs) for s in ss]
        sizes = [sum(counts[i] for i in d) for d in draws]
        for a,b in [('R11','R0'),('R5','R0'),('R11','R5'),('R11','pure'),('R11','R4'),('R11','random')]:
            row = dict(**header,method=a,comparator=b)
            for m,k in [('hit','hit_pp'),('cumulative_gain','score')]:
                vals = [fsum(pair(g,a,b,m) for g in gs if source[g]==s) for s in ss]
                row[k] = fsum(vals)/len(gs)
                row[k+'_lo'],row[k+'_hi'] = ci(sum(vals[i] for i in d)/size for d,size in zip(draws,sizes))
            paired.append(row)
    save('summary',summaries)
    save('paired',paired)
    print('Recomputed four evaluations, 24 paired contrasts and source-clustered percentile intervals.')

if __name__ == '__main__':
    main()
