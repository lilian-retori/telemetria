#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
atraso_tabela.py (v4.2 final - pareamento otimo do dia, 1 para 1)
Mede atraso por viagem contra a tabela oficial da URBS.

LINHAGEM:
  v3   janela +-45 min por horario, observacao compartilhada (contagem dupla)
  v4.0 clusters da fila inteira (fundia veiculos estacionados: mediana ~25)
  v4.1 episodios por veiculo + guloso por horario (cascata: uma viagem sem
       onibus roubava o episodio da seguinte)
  v4.2 PAREAMENTO OTIMO por (linha x ponto x dia). Na primeira versao desta
       regra, deixar horario sem observacao custava zero e o algoritmo
       pulava quase todos os pares. Corrigido: horario sem observacao custa
       a janela (45); como qualquer par valido custa menos, o otimo maximiza
       os pares e minimiza a soma dos atrasos.

REGRAS:
  - Episodios de presenca no raio sao construidos por VEICULO (folga > gap
    separa episodios do mesmo veiculo); episodios com duracao > episodio-max
    so casam se nao houver episodio curto disponivel.
  - Cada episodio e usado no maximo uma vez; cada horario recebe no maximo
    um episodio; viagens sem observacao NAO entram no atraso_min e ganham
    indicador proprio no resumo (viagens_sem_obs, cobertura_obs_pct).

Uso:
  python atraso_tabela_v4_2.py --de 2026-09-01 --ate 2026-09-29 --trajetorias outputs/trajetorias_v2 --saida outputs/atrasos_v42_2026
"""
import argparse
import json
import lzma
import re
import sys
import unicodedata
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

RAIO_M = 200.0
JANELA_MIN = 45
RAIO_TERRA = 6371000.0
PENALIDADE_EPISODIO_LONGO = 10_000.0

ALIAS_NOME = ["NOME", "NOME_PTO_PARADA_TH", "NOME_PTO", "PONTO", "NOME_ABREVIADO", "NOME_PTO_ABREVIADO", "POI_NAME"]
ALIAS_LAT = ["LAT", "LATITUDE", "POI_LAT"]
ALIAS_LON = ["LON", "LONGITUDE", "LNG", "POI_LON"]
QUALI = {"BAIRRO", "ESTACAO", "TUBO", "TERMINAL", "PRACA", "TRAVESSA", "RUA", "AV", "ALAMEDA", "LARGO"}

DIA_POR_WEEKDAY = {0: "1", 1: "1", 2: "1", 3: "1", 4: "1", 5: "2", 6: "3"}

VERSAO_METODO = "v4_2_pareamento_otimo"


def limpar_qualificador(s):
    return re.sub(r"\(.*?\)", "", str(s)).strip()


def norm(s):
    s = unicodedata.normalize("NFKD", limpar_qualificador(s)).encode("ascii", "ignore").decode()
    s = re.sub(r"[^A-Z0-9 ]", " ", s.upper())
    return " ".join(s.split())


def abrir(path: Path):
    return lzma.open(path, "rt", encoding="utf-8") if path.suffix == ".xz" else open(path, "r", encoding="utf-8")


def ler_json_ou_ndjson(path: Path):
    with abrir(path) as f:
        texto = f.read()
    try:
        return json.loads(texto)
    except json.JSONDecodeError:
        return [json.loads(l) for l in texto.splitlines() if l.strip()]


def carregar_tabela(pasta: Path, data: str):
    d0 = pd.Timestamp(data)
    for cand in (d0 + timedelta(days=1), d0, d0 - timedelta(days=1)):
        padrao = f"{cand.strftime('%Y_%m_%d')}_tabelaLinha.json*"
        alvo = sorted(Path(pasta).rglob(padrao))
        if alvo:
            df = pd.DataFrame(ler_json_ou_ndjson(alvo[0]))
            df["COD"] = df["COD"].astype(str).str.strip()
            df["minutos_prev"] = (df["HORA"].str.slice(0, 2).astype(int) * 60
                                  + df["HORA"].str.slice(3, 5).astype(int))
            df["PONTO_NORM"] = df["PONTO"].map(norm)
            df["_arquivo_tabela"] = alvo[0].name
            return df
    return None


def filtrar_dia(tabela, data):
    dia_alvo = DIA_POR_WEEKDAY[pd.Timestamp(data).weekday()]
    disponiveis = sorted(set(tabela["DIA"].astype(str)))
    if dia_alvo not in disponiveis:
        dia_alvo = disponiveis[0]
        print(f"  aviso: DIA do weekday ausente; usando DIA={dia_alvo}")
    return tabela[tabela["DIA"].astype(str) == dia_alvo]


def numerico(serie):
    return pd.to_numeric(serie.astype(str).str.replace(",", ".", regex=False), errors="coerce")


def carregar_pontos(bases):
    coord, achados = {}, []
    for base in bases:
        for padrao in ("*pois*", "*pontosLinha*"):
            achados.extend(sorted(Path(base).rglob(f"*_{padrao}.json*")))
    for p in achados:
        if p.suffix not in (".xz", ".gz") and not p.name.endswith(".json"):
            continue
        try:
            obj = ler_json_ou_ndjson(p)
        except Exception:
            continue
        df = pd.DataFrame([r for r in obj if isinstance(r, dict)])
        col_nome = next((c for c in ALIAS_NOME if c in df.columns), None)
        col_lat = next((c for c in ALIAS_LAT if c in df.columns), None)
        col_lon = next((c for c in ALIAS_LON if c in df.columns), None)
        if not (col_nome and col_lat and col_lon):
            continue
        df["_n"] = df[col_nome].map(norm)
        df["_lat"] = numerico(df[col_lat])
        df["_lon"] = numerico(df[col_lon])
        df = df.dropna(subset=["_lat", "_lon"])
        for _, r in df.iterrows():
            coord.setdefault(r["_n"], (r["_lat"], r["_lon"]))
    return coord, achados


def score_palavras(q_words, c_words):
    comum = sum(1 for q in q_words if any(w.startswith(q) or q.startswith(w) for w in c_words))
    return comum / len(q_words)


def casar_tiers(base, coord, limiar):
    if base in coord:
        return coord[base]
    for nome, c in coord.items():
        if nome.startswith(base) or base.startswith(nome):
            return c
    qw = base.split()
    melhor, melhor_c = 0.0, None
    for nome, c in coord.items():
        s = score_palavras(qw, nome.split())
        if s > melhor:
            melhor, melhor_c = s, c
    if melhor >= limiar:
        return melhor_c
    return None


def casar_ponto(ponto_norm, coord):
    c = casar_tiers(ponto_norm, coord, 0.75)
    if c is not None:
        return c
    toks = ponto_norm.split()
    if len(toks) >= 2 and toks[0] in QUALI:
        curto = " ".join(toks[1:])
        c = casar_tiers(curto, coord, 1.0)
        if c is not None:
            return c
        cand = [cc for nome, cc in coord.items() if curto in nome.split()]
        if cand:
            return (sum(x[0] for x in cand) / len(cand),
                    sum(x[1] for x in cand) / len(cand))
    return None


def hav_m(lat1, lon1, lat2, lon2):
    lat1, lat2 = np.radians(lat1), np.radians(lat2)
    dlon = np.radians(np.asarray(lon2) - np.asarray(lon1))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(np.radians(lat2)) * np.sin(dlon / 2) ** 2
    return 2 * RAIO_TERRA * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def episodios_por_veiculo(df_sel: pd.DataFrame, gap_min: int):
    medianas, duracoes = [], []
    if df_sel.empty:
        return np.array([]), np.array([])
    for _, gv in df_sel.groupby("veiculo"):
        mins = np.sort(gv["min_dia"].to_numpy())
        if len(mins) == 0:
            continue
        quebras = np.where(np.diff(mins) > gap_min)[0] + 1
        for g in np.split(mins, quebras):
            medianas.append(float(np.median(g)))
            duracoes.append(int(g[-1] - g[0] + 1))
    ordem = np.argsort(medianas)
    return np.array(medianas)[ordem], np.array(duracoes)[ordem]


def delta_circular(obs, prev):
    d = obs - prev
    d = np.where(d > 720, d - 1440, d)
    d = np.where(d < -720, d + 1440, d)
    return d


def pareamento_otimo(obs, dur, previstos, janela, episodio_max):
    """Pareamento 1-para-1 de custo minimo (alinhamento de sequencias).

    Custos: horario sem observacao = janela; episodio nao usado = zero;
    par = |atraso| (+ penalidade de episodio longo), so se |atraso| <= janela.
    """
    n, m = len(previstos), len(obs)
    if n == 0:
        return [], 0
    if m == 0:
        return [], n

    pen = np.where(dur > episodio_max, PENALIDADE_EPISODIO_LONGO, 0.0)
    D = delta_circular(obs[None, :], previstos[:, None])
    ad = np.abs(D)
    custo_par = np.where(ad <= janela, ad + pen[None, :], np.inf)
    gap_pen = float(janela)

    INF = np.inf
    dp = np.full((n + 1, m + 1), INF)
    dp[0, :] = 0.0
    for i in range(1, n + 1):
        dpi, dpa = dp[i], dp[i - 1]
        ci = custo_par[i - 1]
        dpi[0] = dpa[0] + gap_pen
        for j in range(1, m + 1):
            s1 = dpa[j] + gap_pen
            s2 = dpi[j - 1]
            s3 = dpa[j - 1] + ci[j - 1]
            dpi[j] = s1 if s1 <= s2 else s2
            if s3 < dpi[j]:
                dpi[j] = s3

    pares = []
    i, j = n, m
    while i > 0:
        if j > 0 and np.isfinite(custo_par[i - 1, j - 1]) and \
           dp[i, j] == dp[i - 1, j - 1] + custo_par[i - 1, j - 1]:
            pares.append((i - 1, j - 1, float(D[i - 1, j - 1])))
            i -= 1; j -= 1
        elif j > 0 and dp[i, j] == dp[i, j - 1]:
            j -= 1
        else:
            i -= 1
    pares.reverse()
    return pares, n - len(pares)


def fmt_hora(minutos: float) -> str:
    m2 = minutos % 1440
    return f"{int(m2 // 60):02d}:{int(m2 % 60):02d}"


def processar_dia(data, args, ponto_coord, pasta_traj):
    tabela = carregar_tabela(args.coleta, data)
    if tabela is None:
        print(f"{data}: sem tabelaLinha; pulando")
        return None
    arq_usado = tabela["_arquivo_tabela"].iloc[0]
    tabela = filtrar_dia(tabela, data)
    nomes_unicos = tabela["PONTO_NORM"].unique()
    coord_ok = {n: casar_ponto(n, ponto_coord) for n in nomes_unicos}
    cob = sum(v is not None for v in coord_ok.values())
    print(f"{data}: tabela {len(tabela)} reg, {len(nomes_unicos)} pontos, "
          f"{cob} com coord | fonte: {arq_usado}")

    lances = []
    prog_total, sem_obs_total = 0, 0
    for traj in sorted(pasta_traj.glob(f"trajetoria_l*_{data}.csv")):
        cod = traj.name.split("_")[1][1:]
        linha_tab = tabela[tabela.COD == cod]
        if linha_tab.empty:
            continue
        t = pd.read_csv(traj, parse_dates=["datahora"])
        if "veiculo" not in t.columns:
            print(f"  {traj.name}: coluna 'veiculo' ausente; dia pulado")
            continue
        t["min_dia"] = (t["datahora"].dt.hour * 60 + t["datahora"].dt.minute)
        for ponto_norm, c in coord_ok.items():
            if c is None:
                continue
            prog = linha_tab[linha_tab.PONTO_NORM == ponto_norm]
            if prog.empty:
                continue
            prog = prog.sort_values("minutos_prev")
            prog_total += len(prog)
            dist = hav_m(c[0], c[1], t["lat"].to_numpy(), t["lon"].to_numpy())
            sel = t.loc[dist <= RAIO_M, ["veiculo", "min_dia"]]
            obs, dur = episodios_por_veiculo(sel, args.gap)
            previstos = prog["minutos_prev"].to_numpy(dtype=float)
            pares, sem_obs = pareamento_otimo(
                obs, dur, previstos, JANELA_MIN, args.episodio_max)
            sem_obs_total += sem_obs
            for ip, io, atraso in pares:
                r = prog.iloc[ip]
                lances.append({
                    "data": data, "COD": cod, "DIA": r["DIA"], "TABELA": r["TABELA"],
                    "NUM": r["NUM"], "PONTO": r["PONTO"],
                    "previsto": r["HORA"],
                    "real": fmt_hora(obs[io]),
                    "atraso_min": round(atraso, 1),
                    "passagens_obs_raio": int(len(obs)),
                    "episodio_longo_usado": bool(dur[io] > args.episodio_max),
                    "metodo": VERSAO_METODO,
                    "lat": c[0], "lon": c[1],
                })
    if not lances:
        return None
    out = pd.DataFrame(lances)
    out.attrs["prog_total"] = prog_total
    out.attrs["sem_obs_total"] = sem_obs_total
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--datas", nargs="+", default=None)
    ap.add_argument("--de", default=None)
    ap.add_argument("--ate", default=None)
    ap.add_argument("--trajetorias", default=r"outputs/trajetorias")
    ap.add_argument("--coleta", default=r"coleta_curitiba")
    ap.add_argument("--pontos", nargs="+", default=[r"data/external", r"coleta_curitiba"])
    ap.add_argument("--saida", default=r"outputs/atrasos_v42")
    ap.add_argument("--gap", type=int, default=5)
    ap.add_argument("--episodio-max", type=int, default=45)
    ap.add_argument("--diagnostico", action="store_true")
    args = ap.parse_args()

    if args.datas:
        datas = args.datas
    else:
        if not (args.de and args.ate):
            sys.exit("Informe --datas ou --de e --ate.")
        ini, fim = pd.Timestamp(args.de), pd.Timestamp(args.ate)
        datas = [(ini + timedelta(days=i)).strftime("%Y-%m-%d")
                 for i in range((fim - ini).days + 1)]

    saida = Path(args.saida); saida.mkdir(parents=True, exist_ok=True)
    ponto_coord, fontes = carregar_pontos(args.pontos)
    print(f"Pontos com coordenada: {len(ponto_coord)} (fontes: {len(fontes)} arquivos)")
    if not ponto_coord:
        sys.exit("Sem coordenadas de pontos; verifique --pontos.")

    if args.diagnostico:
        data = datas[0]
        tabela = carregar_tabela(args.coleta, data)
        if tabela is None:
            sys.exit(f"Sem tabelaLinha para {data}")
        tabela = filtrar_dia(tabela, data)
        nomes = tabela["PONTO_NORM"].unique()
        casados = [n for n in nomes if casar_ponto(n, ponto_coord)]
        nao = [n for n in nomes if n not in set(casados)]
        print(f"{data}: {len(casados)}/{len(nomes)} casados ({100 * len(casados) / len(nomes):.0f}%)")
        print("Exemplos casados:", casados[:10])
        print("Exemplos NAO casados:", nao[:10])
        print("DIA codes:", sorted(tabela["DIA"].unique()), "| fonte:", tabela["_arquivo_tabela"].iloc[0])
        return

    todos, resumos = [], []
    for data in datas:
        lances = processar_dia(data, args, ponto_coord, Path(args.trajetorias))
        if lances is None or lances.empty:
            continue
        pt, so = lances.attrs["prog_total"], lances.attrs["sem_obs_total"]
        todos.append(lances)
        for dia_cod, grp in lances.groupby("DIA"):
            resumos.append({
                "data": data, "DIA": dia_cod,
                "viagens_programadas": pt, "viagens_sem_obs": so,
                "cobertura_obs_pct": round(100 * (pt - so) / pt, 1) if pt else None,
                "pontos_casados": len(grp),
                "linhas": grp.COD.nunique(),
                "atraso_mediano_min": round(float(grp.atraso_min.median()), 1),
                "atraso_p90_min": round(float(grp.atraso_min.quantile(0.9)), 1),
                "metodo": VERSAO_METODO})
    if todos:
        full = pd.concat(todos, ignore_index=True)
        full.to_csv(saida / "atrasos_por_ponto.csv", index=False)
        pd.DataFrame(resumos).to_csv(saida / "resumo_atrasos.csv", index=False)
        print(pd.DataFrame(resumos).to_string(index=False))
        print(f"\nGravados em {saida}: atrasos_por_ponto.csv, resumo_atrasos.csv")
        print(f"Metodo: {VERSAO_METODO} | gap: {args.gap} min | episodio-max: {args.episodio_max} min")
    else:
        print("Nenhum lance casado. Rode --diagnostico.")


if __name__ == "__main__":
    main()