#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gerar_artefatos_site.py
Le as series v4.2 (atrasos_por_ponto.csv dos tres periodos) e gera os JSONs
que o site consome: kpis.json, gargalos.json, evolucao.json.

Uso:
    python gerar_artefatos_site.py --saida site/data
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

DIAS_FRACOS_17 = {'2017-03-02', '2017-03-03', '2017-03-07', '2017-03-10',
                  '2017-03-14', '2017-03-15', '2017-03-30', '2017-03-31'}
N_MIN = 15
ROTULO = {'2017': 'mar/2017', '2023': 'ago/2023', '2026': 'set/2026'}


def achar_raiz():
    try:
        base = Path(__file__).resolve().parent
    except NameError:
        base = Path.cwd()
    for p in [base, *base.parents][:6]:
        if (p / 'outputs').is_dir():
            return p
    raise FileNotFoundError("pasta 'outputs' nao encontrada")


def carregar(raiz, ano):
    f = raiz / 'outputs' / f'atrasos_v42_{ano}' / 'atrasos_por_ponto.csv'
    if not f.exists():
        raise FileNotFoundError(f"nao encontrado: {f}")
    d = pd.read_csv(f)
    d['COD'] = d.COD.astype(str)
    d['hora'] = d.previsto.str[:2].astype(int)
    if ano == '2017':
        d = d[~d.data.isin(DIAS_FRACOS_17)]
    return d


def faixa(hora):
    if hora < 7: return 'ate 6h'
    if hora < 10: return '7-9h'
    if hora < 17: return '10-16h'
    if hora < 20: return '17-19h'
    return '20h+'


def classificar(grupo):
    p90 = grupo.atraso_min.quantile(0.9)
    pct_adiant = (grupo.atraso_min < -10).mean() * 100
    if pct_adiant > 30:
        return 'referencia deslocada (revisar)'
    if p90 >= 25:
        return 'gargalo forte (baixa frequencia)'
    if p90 >= 15:
        return 'gargalo moderado'
    return 'normal'


def _limpo(v):
    if v is None:
        return None
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating, float)):
        return None if (pd.isna(v) or np.isinf(v)) else float(v)
    return v


def _registros(df):
    return [{k: _limpo(v) for k, v in r.items()} for r in df.to_dict(orient='records')]


def kpis_periodo(d, ano):
    u = d[d.DIA == 1]
    out = {
        'periodo': ROTULO[ano],
        'dias_analisados': int(d.data.nunique()),
        'linhas': int(d.COD.nunique()),
        'pontos': int(d.groupby(['lat', 'lon']).ngroups),
        'obs_total': int(len(d)),
        'dias_uteis': {
            'obs': int(len(u)),
            'mediana_min': round(float(u.atraso_min.median()), 1),
            'p90_min': round(float(u.atraso_min.quantile(0.9)), 1),
            'p95_min': round(float(u.atraso_min.quantile(0.95)), 1),
        },
    }
    for dia, nome in [(2, 'sabado'), (3, 'domingo')]:
        s = d[d.DIA == dia]
        if len(s):
            out[nome] = {'obs': int(len(s)),
                         'p90_min': round(float(s.atraso_min.quantile(0.9)), 1)}
    resumo = d.attrs.get('resumo')
    if resumo is not None and len(resumo):
        u_res = resumo[resumo.DIA == 1]
        if len(u_res):
            out['cobertura_obs_pct_media'] = round(float(u_res.cobertura_obs_pct.mean()), 1)
    return out


def ranking_gargalos(dados, ano_ref='2026'):
    ref = dados[ano_ref]
    u = ref[ref.DIA == 1].copy()
    pico = u[u.hora.between(17, 19)]
    g = pico.groupby(['COD', 'PONTO', 'lat', 'lon']).agg(
        n=('atraso_min', 'size'),
        mediana=('atraso_min', 'median'),
        p90=('atraso_min', lambda s: s.quantile(0.9)),
        p95=('atraso_min', lambda s: s.quantile(0.95)),
    ).reset_index()
    g = g[g.n >= N_MIN].copy()
    cls = pico.groupby(['COD', 'PONTO'], group_keys=False).apply(
        classificar, include_groups=False).rename('avaliacao')
    g = g.merge(cls, on=['COD', 'PONTO'], how='left')
    for ano in ['2017', '2023']:
        dd = dados[ano]
        dd_u = dd[(dd.DIA == 1) & (dd.hora.between(17, 19))].copy()
        dd_u['plat'] = dd_u.lat.round(3); dd_u['plon'] = dd_u.lon.round(3)
        p90p = dd_u.groupby(['plat', 'plon'])['atraso_min'].quantile(0.9).rename(f'p90_{ano}')
        g['plat'] = g.lat.round(3); g['plon'] = g.lon.round(3)
        g = g.merge(p90p, on=['plat', 'plon'], how='left')
    g = g.sort_values('p90', ascending=False)
    for c in ['mediana', 'p90', 'p95', 'p90_2017', 'p90_2023']:
        if c in g: g[c] = g[c].round(1)
    return g


def evolucao(dados):
    frames = []
    for ano, d in dados.items():
        u = d[(d.DIA == 1) & (d.hora.between(17, 19))].copy()
        u['plat'] = u.lat.round(3); u['plon'] = u.lon.round(3)
        g = u.groupby(['plat', 'plon']).agg(
            **{f'p90_{ano}': ('atraso_min', lambda s: round(float(s.quantile(0.9)), 1)),
               f'obs_{ano}': ('atraso_min', 'size')}).reset_index()
        frames.append(g)
    ev = frames[0]
    for f in frames[1:]:
        ev = ev.merge(f, on=['plat', 'plon'], how='outer')
    if {'p90_2017', 'p90_2026'} <= set(ev.columns):
        ev['delta_17_26'] = (ev.p90_2026 - ev.p90_2017).round(1)
        ev['tendencia'] = np.where(ev.delta_17_26 >= 5, 'piorou',
                            np.where(ev.delta_17_26 <= -5, 'melhorou', 'estavel'))
    return ev


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--saida', default='site/data')
    args = ap.parse_args()
    raiz = achar_raiz()
    saida = Path(args.saida)
    saida.mkdir(parents=True, exist_ok=True)

    print('carregando series v4.2...')
    dados = {ano: carregar(raiz, ano) for ano in ['2017', '2023', '2026']}
    for ano in dados:
        f_res = raiz / 'outputs' / f'atrasos_v42_{ano}' / 'resumo_atrasos.csv'
        if f_res.exists():
            dados[ano].attrs['resumo'] = pd.read_csv(f_res)

    kpis = {ano: kpis_periodo(d, ano) for ano, d in dados.items()}
    (saida / 'kpis.json').write_text(json.dumps(kpis, ensure_ascii=False, indent=2), encoding='utf-8')
    print('kpis.json gravado')

    g = ranking_gargalos(dados)
    registros = _registros(g.head(20))
    (saida / 'gargalos.json').write_text(
        json.dumps({'periodo_referencia': ROTULO['2026'], 'n_min': N_MIN, 'gargalos': registros},
                   ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'gargalos.json gravado ({len(registros)} pontos)')

    ev = evolucao(dados)
    ev_reg = _registros(ev)
    resumo_tend = ev.tendencia.value_counts().to_dict() if 'tendencia' in ev else {}
    (saida / 'evolucao.json').write_text(
        json.dumps({'resumo_tendencia': resumo_tend, 'pontos': ev_reg}, ensure_ascii=False, indent=2),
        encoding='utf-8')
    print(f'evolucao.json gravado ({len(ev_reg)} pontos)')

    print('\n--- KPIs dias uteis ---')
    for ano in ['2017', '2023', '2026']:
        k = kpis[ano]
        print(f"{k['periodo']}: p90 {k['dias_uteis']['p90_min']} min, cobertura {k.get('cobertura_obs_pct_media', 'N/D')}%")
    print('\n--- Top 5 gargalos (ref 2026) ---')
    print(g.head(5)[['COD', 'PONTO', 'p90', 'n', 'avaliacao']].to_string(index=False))
    print(f'\nArtefatos em: {saida.resolve()}')


if __name__ == '__main__':
    main()