#!/usr/bin/env python3
"""d2_policy_replay.py - Agente C (Ash) / Ciclo 0
Per-case replay of verifier-first policy over BoK arm JSONs.
Addresses E-D2 gap: Ember's script reported arm aggregates ("proxy") but did not
compute the actual per-case policy outcome.

Inputs: JSON files with shape {"results":[{"id","strict_pass","wall_s","decode_tokens","attempts",...}, ...]}
Policy (P3 verifier-first, proxy using repair2 arm as the repair action):
  - if greedy.strict_pass == True: ACCEPT greedy (stop, no extra spend)
  - if greedy.strict_pass == False: take repair2 outcome (one repair attempt budget)
  - UNKNOWN is not representable in BoK strict_pass; reported as limitation.
Outputs: per-case table + aggregate metrics.
NO VERIFICADA: replay over published artifacts, not a model run.
"""
from __future__ import annotations
import argparse, json, hashlib, os

def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)

def sha256(path):
    h=hashlib.sha256()
    with open(path,'rb') as f: h.update(f.read())
    return h.hexdigest()

def idx(results):
    return {r['id']: r for r in results}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--greedy', required=True)
    ap.add_argument('--repair2', required=True)
    ap.add_argument('--k4', required=True)
    ap.add_argument('--out', default='')
    args = ap.parse_args()
    g = idx(load(args.greedy)['results'])
    r2 = idx(load(args.repair2)['results'])
    k4 = idx(load(args.k4)['results'])
    ids = sorted(g.keys())
    rows = []
    for i in ids:
        gr, rp, k = g[i], r2[i], k4[i]
        # P3 per-case: stop on pass, else take repair2
        if gr['strict_pass']:
            p3_pass, p3_tok, p3_wall, p3_att, action = True, gr['decode_tokens'], gr['wall_s'], gr['attempts'], 'stop_on_pass'
        else:
            p3_pass, p3_tok, p3_wall, p3_att, action = rp['strict_pass'], rp['decode_tokens'], rp['wall_s'], rp['attempts'], 'repair_after_fail'
        rows.append({
            'id': i,
            'greedy_pass': gr['strict_pass'], 'repair2_pass': rp['strict_pass'], 'k4_pass': k['strict_pass'],
            'p3_pass': p3_pass, 'p3_action': action,
            'greedy_tok': gr['decode_tokens'], 'repair2_tok': rp['decode_tokens'], 'k4_tok': k['decode_tokens'], 'p3_tok': p3_tok,
            'greedy_wall': gr['wall_s'], 'repair2_wall': rp['wall_s'], 'k4_wall': k['wall_s'], 'p3_wall': p3_wall,
            'p3_attempts': p3_att,
        })
    def agg(key_pass, key_tok, key_wall, key_att=None):
        n=len(rows)
        passed=sum(1 for x in rows if x[key_pass])
        tok=sum(x[key_tok] for x in rows)/n
        wall=sum(x[key_wall] for x in rows)
        att=sum(x[key_att] for x in rows)/n if key_att else None
        return {'passed':passed,'n':n,'mean_tokens':round(tok,2),'wall_s':round(wall,2),'mean_attempts':round(att,3) if att is not None else None}
    summary = {
        'policy_P0_greedy': agg('greedy_pass','greedy_tok','greedy_wall'),
        'policy_P1_k4_fixed': agg('k4_pass','k4_tok','k4_wall'),
        'policy_P2_repair2_always_arm': agg('repair2_pass','repair2_tok','repair2_wall'),
        'policy_P3_verifier_first_per_case': agg('p3_pass','p3_tok','p3_wall','p3_attempts'),
        'notes': [
            'NO VERIFICADA: replay over published BoK artifacts, not a model run.',
            'UNKNOWN not representable (strict_pass is bool); real verifier-first would abstain on UNKNOWN.',
            'Per-case policy uses greedy.strict_pass as verifier outcome proxy; traces not paired.',
            'Regression risk: any case where greedy passes but repair2 fails is hidden by P3 (counted as stop_on_pass) but shows repair2 instability.',
            'Cost of verifier not included.',
        ],
        'inputs_sha256': {os.path.basename(args.greedy):sha256(args.greedy), os.path.basename(args.repair2):sha256(args.repair2), os.path.basename(args.k4):sha256(args.k4)},
    }
    # regressions/rescues visible in arms
    regressions=[r['id'] for r in rows if r['greedy_pass'] and not r['repair2_pass']]
    rescues=[r['id'] for r in rows if (not r['greedy_pass']) and r['repair2_pass']]
    summary['repair2_vs_greedy']={'rescues':rescues,'regressions':regressions,'net':len(rescues)-len(regressions)}
    out = {'summary':summary,'rows':rows}
    text = json.dumps(out, ensure_ascii=False, indent=2)
    if args.out:
        with open(args.out,'w',encoding='utf-8') as f: f.write(text)
    print(text)
if __name__=='__main__':
    main()
