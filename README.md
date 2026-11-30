# 🚌 Telemetria de Ônibus: Diagnóstico Geoespacial de Lentidão e Previsão de Atrasos 

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![GeoPandas & GIS](https://img.shields.io/badge/GIS-GeoPandas%20%7C%20Leaflet-green.svg)](#4-tecnologias-espaciais-e-escala-geográfica)
[![Scikit-Learn](https://img.shields.io/badge/ML-Quantile%20GBM-orange.svg)](#3-arquitetura-do-pipeline-e-metodologia)
[![Code Style: Black & Ruff](https://img.shields.io/badge/Code%20Quality-Ruff%20%7C%20Black%20%7C%20Pytest-lightgrey.svg)](#6-instalação-execução-e-qualidade-de-código)

> **Pipeline geoespacial e preditivo auditável** para transformar registros brutos de telemetria GNSS/AVL do transporte coletivo de Curitiba (URBS) em indicadores espaciais de lentidão, mapas interativos contextualizados e estimativas de risco de atraso extremo.

---

## 📋 Sumário
1. [Visão Geral, Problema e Originalidade](#1-visão-geral-problema-e-originalidade)
2. [Alinhamento com os ODS](#2-alinhamento-com-os-objetivos-de-desenvolvimento-sustentável-ods)
3. [Arquitetura do Pipeline e Metodologia](#3-arquitetura-do-pipeline-e-metodologia)
4. [Tecnologias Espaciais e Escala Geográfica](#4-tecnologias-espaciais-e-escala-geográfica)
5. [Principais Resultados](#5-principais-resultados)
6. [Estrutura do Repositório](#6-estrutura-do-repositório)
7. [Instalação, Execução e Qualidade de Código](#7-instalação-execução-e-qualidade-de-código)
8. [Viabilidade, Limitações Explícitas e Próximos Passos](#8-viabilidade-limitações-explícitas-e-próximos-passos)
9. [Referências](#9-referências)

---

## 1. Visão Geral, Problema e Originalidade

### O Problema
Sistemas de monitoramento automático de veículos (AVL/GNSS) geram milhões de coordenadas diárias da frota de ônibus, mas o dado bruto, sem tratamento geoespacial e auditoria, não orienta a tomada de decisão operacional por três motivos principais:
1. **Confusão entre operação e congestionamento:** Análises ingênuas tratam qualquer deslocamento abaixo de um limiar de velocidade como trânsito lento, misturando embarque em pontos de parada, semáforos e terminais com gargalos reais de circulação viária.
2. **Viés de volume absoluto:** Rankings baseados apenas na contagem total de registros lentos concentram a atenção no centro urbano (onde há maior sobreposição de linhas) e invisibilizam corredores suburbanos com alta severidade relativa.
3. **Ocultação da cauda de atrasos:** Indicadores baseados apenas na média ou mediana mascaram atrasos severos recorrentes que comprometem a confiabilidade do serviço para o passageiro.

### Pergunta Norteadora
> *"Quais áreas apresentam baixa velocidade recorrente nos veículos observados, em quais horários, com qual cobertura de dados e qual o risco esperado de atraso extremo antes da partida?"*

### Diferenciais e Originalidade da Solução
* **Indicador de Intensidade (`percentual_lentidao`):** Substitui o ranking por volume absoluto pela proporção de pares lentos sobre o total de observações válidas por célula espacial, revelando gargalos críticos em eixos periféricos.
* **Classificação Contextual por Proximidade a Paradas:** Separa automaticamente gargalos *de movimento* de retenções operacionais de embarque e zonas de terminal/estação-tubo.
* **Previsão da Cauda de Atraso sem Vazamento de Dados:** Emprega regressão quantílica utilizando exclusivamente variáveis conhecidas *antes* da viagem para antecipar atrasos críticos.
* **Replicabilidade:** Arquitetura modular compatível com qualquer sistema de transporte público que disponha de telemetria GPS e malha viária/GTFS.

---

## 2. Alinhamento com os Objetivos de Desenvolvimento Sustentável (ODS)

* **ODS 11 — Cidades e Comunidades Sustentáveis (Meta 11.2):** Fornece evidências auditáveis para priorização viária (faixas exclusivas, sincronismo semafórico e ajuste de tabelas horárias), aumentando a previsibilidade e a eficiência do transporte coletivo.
* **ODS 9 — Indústria, Inovação e Infraestrutura:** Moderniza a gestão da mobilidade urbana com engenharia de dados abertos, geoprocessamento e aprendizado de máquina interpretável de baixo custo computacional.
* **ODS 13 — Ação Contra a Mudança Global do Clima:** Reduz retenções em marcha lenta e torna o transporte público mais competitivo frente ao automóvel individual, contribuindo para a mitigação de emissões urbanas.

---

## 3. Arquitetura do Pipeline e Metodologia

O fluxo de dados foi estruturado em quatro etapas auditáveis de ponta a ponta:

```text
[Telemetria Bruta .json.xz] 
       │
       ▼
(1) Auditoria & Cinemática ──► Validação de schema, Haversine, Δt ∈ (0, 300s], filtro > 80 km/h
       │
       ▼
(2) Análise Espacial ────────► Células de grade (percentual_lentidao < 15 km/h) + Buffers de parada
       │
       ▼
(3) Snap GPS → Shape ────────► Map-matching (raio ≤ 200m) + Cruzamento com tabela oficial (janela ±45m)
       │
       ▼
(4) Modelagem Preditiva ─────► Regressão Quantílica (p90) com validação temporal estrita (2017–2026)
