# 🚌 Telemetria de Ônibus: Diagnóstico Geoespacial de Lentidão e Previsão de Atrasos 

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![GeoPandas & GIS](https://img.shields.io/badge/GIS-GeoPandas%20%7C%20Leaflet-green.svg)](#4-tecnologias-espaciais-e-escala-geográfica)
[![Scikit-Learn](https://img.shields.io/badge/ML-Quantile%20GBM-orange.svg)](#3-arquitetura-do-pipeline-e-metodologia)
[![Code Style: Black & Ruff](https://img.shields.io/badge/Code%20Quality-Ruff%20%7C%20Black%20%7C%20Pytest-lightgrey.svg)](#7-instalação-execução-e-qualidade-de-código)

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
> *"Quais áreas apresentam baixa velocidade recorrente nos veículos observados, em quais horários, com qual cobertura de dados e qual o risco esperado de atraso extremo ($p90$) antes da partida?"*

### Diferenciais e Originalidade da Solução
* **Indicador de Intensidade (`percentual_lentidao`):** Substitui o ranking por volume absoluto pela proporção de pares lentos ($< 15\text{ km/h}$) sobre o total de observações válidas por célula espacial, revelando gargalos críticos em eixos periféricos.
* **Classificação Contextual por Proximidade a Paradas:** Separa automaticamente gargalos *de movimento* (ocorrendo a $> 100\text{ m}$ de paradas) de retenções operacionais de embarque ($\le 30\text{ m}$) e zonas de terminal/estação-tubo.
* **Previsão da Cauda de Atraso ($p90$) sem Vazamento de Dados:** Emprega regressão quantílica (`HistGradientBoostingRegressor`, quantil $0,9$) utilizando exclusivamente variáveis conhecidas *antes* da viagem para antecipar atrasos críticos.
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
```

### Escopo e Bases de Dados
* **Telemetria Geoespacial Contínua (31 dias — 05/09/2026 a 05/10/2026):** Cerca de **3,5 milhões de registros brutos por dia útil** (1,6 a 2,1 milhões nos fins de semana), abrangendo 19 dias úteis, 5 sábados, 4 domingos, 1 feriado (07/09), 1 dia de anomalia de cobertura (08/09) e o dia de eleição (04/10), com **$> 99,5\%$ de pares válidos** após auditoria.
* **Base Histórica de Aderência e Machine Learning (45 linhas):** **409.154 passagens programadas** em pontos de controle distribuídas em três períodos:
  * Março/2017: `123.960` passagens (22 dias válidos; 8 dias excluídos por falha de captura GPS).
  * Agosto/2023: `137.719` passagens (28 dias).
  * Setembro/2026: `147.475` passagens (29 dias).

### Regras de Qualidade e Parâmetros Operacionais
A unidade básica de análise é o par de posições consecutivas de um mesmo veículo (`VEIC`, `DTHR`, `LAT`, `LON`), descartando duplicatas e registros conflitantes (mesmo *timestamp* em coordenadas distintas). A velocidade é obtida pela distância geodésica Haversine dividida pelo intervalo temporal:

$$v_{\text{km/h}} = \frac{d_{\text{metros}}}{\Delta t_{\text{segundos}}} \times 3{,}6$$

| Parâmetro | Valor Padrão | Finalidade Analítica |
| :--- | :---: | :--- |
| **Intervalo temporal ($\Delta t$)** | $(0\text{ s},\ 300\text{ s}]$ | Evitar divisão por zero, retrocesso temporal e interpolação em lacunas longas |
| **Velocidade máxima plausível** | $80\text{ km/h}$ | Filtrar saltos e *outliers* de GPS |
| **Quase-parada** | $\le 1\text{ km/h}$ | Isolar imobilização operacional |
| **Limiar de baixa velocidade** | $< 15\text{ km/h}$ | Indicador exploratório de lentidão (`percentual_lentidao`) |
| **Raio de *snap* (GPS $\rightarrow$ *shape*)** | $\le 200\text{ m}$ | Associar passagens ao itinerário oficial e pontos de controle (janela $\pm 45\text{ min}$) |

### Modelagem Preditiva ($p90$) e Escolha Técnica
* **Algoritmo:** `HistGradientBoostingRegressor` (`scikit-learn`) configurado com `loss='quantile'`, `quantile=0.9`, 300 iterações, taxa de aprendizado `0.06`, 31 folhas e mínimo de 60 amostras por folha.
* **Justificativa Técnica:** A escolha por *Gradient Boosting* em detrimento de arquiteturas profundas (como LSTM) fundamenta-se na estrutura tabular dos dados, no volume moderado (~150 mil registros por janela), no baixo custo computacional de implantação em órgãos públicos e na maior interpretabilidade para o gestor (em alinhamento com *Taparia, 2020*).
* **Prevenção de Vazamento (*Data Leakage*):** O modelo utiliza exclusivamente *features* conhecidas antes da partida: `linha`, par `linha×ponto`, `minuto do dia`, `hora`, `tipo de dia` (útil, sábado, domingo), `headway` programado e `viagens programadas na hora`.
* **Validação Temporal:** Divisão estritamente cronológica sem embaralhamento (Cenário principal: treino em `2017 + 2023` $\rightarrow$ teste em `2026`; Cenário secundário: treino em `2017` $\rightarrow$ teste em `2023`), avaliada pela perda **Pinball ($q=0{,}9$)** e **taxa de cobertura** (meta: $90\%$), com intervalos de confiança estimados via *bootstrap* por dia (2.000 reamostragens).

---

## 4. Tecnologias Espaciais e Escala Geográfica

* **Dados e Sensores:** Telemetria GNSS/AVL embarcada na frota de transporte coletivo e geometrias vetoriais oficiais da rede de transporte (`shapes`, pontos de parada e terminais/estações-tubo).
* **Processamento Geoespacial:**
  * Cálculo de distâncias geodésicas (Haversine) e agregação espacial em células de grade regulares.
  * Análise de proximidade (*buffering* espacial) para classificação contextual dos gargalos:
    * **Em parada:** distância $\le 30\text{ m}$
    * **Próximo de parada:** distância entre $30\text{ m}$ e $100\text{ m}$
    * **Fora de parada (gargalo de circulação):** distância $> 100\text{ m}$
    * **Zona de terminal / estação-tubo:** classificação heurística associada à infraestrutura de integração.
  * *Map-matching* (`snap` GPS $\rightarrow$ *shape*) respeitando sentido e sequência da linha.
* **Produto Espacial Gerado:** Painel cartográfico interativo desenvolvido em **Leaflet/Esri** (`outputs/maps/mapa_baixa_velocidade.html`), equipado com filtros combináveis por contexto espacial e tipo de dia, busca textual, tabela paginada, localização rápida no mapa e exportação CSV da seleção.
* **Escala Geográfica:** Escala **municipal/metropolitana** (Curitiba – PR), adequada à dinâmica intraurbana de corredores troncais e alimentadores.

---

## 5. Principais Resultados

### 5.1. Diagnóstico Espacial e Padrão Temporal (31 dias — Set–Out/2026)
* **Sazonalidade Semanal:** Dias úteis apresentaram média de **26,9%** dos pares válidos abaixo de $15\text{ km/h}$ (com perfil bimodal marcado nos picos da manhã e fim de tarde), contra **23,3%** aos sábados e **20,3%** aos domingos. O feriado (07/09) e o dia de eleição (04/10) reproduziram o comportamento típico de domingo.
* **Reposicionamento de Prioridades (Intensidade vs. Volume):** Embora a região central lidere em volume absoluto de registros lentos, o indicador de intensidade revelou que corredores suburbanos — com destaque para **Estrada do Ganchinho** e **Umbará** — concentram proporções de baixa velocidade iguais ou superiores às da área central.
* **Aderência Exploratória à Tabela (11 linhas, 11.807 passagens):** Mediana de atraso entre `0,0` e `-1,0 min`, $p90$ global de `10,0 min`, **55%** das passagens dentro da margem de pontualidade ($\pm 5\text{ min}$) e **5%** com atraso $\ge 15\text{ min}$.

### 5.2. Desempenho do Modelo Quantílico ($p90$ de Atraso)

| Cenário de Validação Temporal | $p90$ Global (min) | Perda Pinball (Baseline Histórico) | Perda Pinball (GBM Quantílico) | Redução vs. Baseline | Cobertura GBM (Meta: 90%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Treino 2017+2023 $\rightarrow$ Teste 2026** | 1,940 | 1,7534 | **1,6169** | **-7,8%** *(IC95%: 7,1–8,7%)* | **90,6%** |
| **Treino 2017 $\rightarrow$ Teste 2023** | 2,017 | 1,9329 | **1,6800** | **-13,1%** | **91,8%** |
| **Controle (sem minuto/headway) 2026** | 1,940 | 1,7534 | **1,6731** | **-4,6%** | **90,8%** |

* **Importância das Variáveis (Permutação no teste 2026):** `minuto do dia` (`0,326`), `headway` (`0,236`) e `linha×ponto` (`0,224`) concentram o maior poder preditivo.
* **Maiores Gargalos Críticos Identificados (Pico da tarde 17h–19h, dias úteis 2026):**
  1. **Linha 865 / Rua Paulo Gorski:** $p90 = 34\text{ min}$ *(contra $5\text{--}8\text{ min}$ entre os picos)*
  2. **Linha 865 / Praça Tiradentes:** $p90 = 33\text{ min}$
  3. **Linha 825 / Bairro Vila Marqueto:** $p90 = 29\text{ min}$
  4. **Linha 815 / Tuiuti Barigui:** $p90 = 27\text{ min}$
  5. **Linha 150 / Canal da Música:** $p90 = 26\text{ min}$

---

## 6. Estrutura do Repositório

```text
telemetria/
├── docs/               # Documentação metodológica, literatura e relatórios técnicos
├── notebooks/          # Notebooks exploratórios e relatórios visuais (relatorio_atrasos.ipynb)
├── scripts/            # Scripts auxiliares de coleta, snap, cruzamento espacial e validação
├── src/
│   └── telemetria/     # Pacote principal do pipeline (auditoria, métricas e exportação)
├── tests/              # Suíte de testes automatizados (pytest)
├── data/               # Diretório local para dados brutos e processados (ignorado no Git)
├── outputs/            # Saídas geradas: tabelas CSV, figuras e mapas interativos HTML
├── pyproject.toml      # Metadados do pacote e configurações de ferramentas (ruff/black)
└── requirements.txt    # Dependências do projeto
```

---

## 7. Instalação, Execução e Qualidade de Código

### Pré-requisitos e Ambiente
Requer **Python 3.10 ou superior**.

```bash
# 1. Crie e ative o ambiente virtual
python -m venv .venv

# Windows (PowerShell/CMD):
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

# 2. Instale o pacote e as dependências de desenvolvimento
pip install -e ".[dev]"
# Ou via requirements:
pip install -r requirements.txt
```

### Execução do Pipeline
Posicione o arquivo de telemetria compactado em `data/raw/` (ex.: `2026_10_06_veiculos.json.xz`, contendo as colunas `VEIC`, `DTHR`, `LAT`, `LON`) e execute:

```bash
# Execução padrão
telemetria-pipeline

# Ou especificando um arquivo de entrada customizado
python -m telemetria.pipeline --input data/raw/meu_arquivo.json.xz
```

**Principais artefatos gerados:**
* `outputs/tables/auditoria.csv` e `registros_rejeitados.csv` (rastreabilidade de qualidade)
* `outputs/tables/telemetria_com_metricas.csv` e `resumo_horario.csv`
* `outputs/maps/mapa_baixa_velocidade.html` (painel cartográfico interativo)

### Testes Automatizados e Padronização
```bash
pytest -q
ruff check src tests
black --check src tests
```

---

## 8. Viabilidade, Limitações Explícitas e Próximos Passos

### Governança e Limitações Metodológicas
* **Indicador Exploratório:** Baixa velocidade observada ($< 15\text{ km/h}$) sinaliza retenção recorrente, mas não constitui isoladamente prova jurídica ou de engenharia de tráfego sobre a causa do congestionamento.
* **Sazonalidade e Cobertura de Pontos:** O teste principal de 2026 cobre o mês de setembro; ademais, os pontos de controle da tabela oficial possuem concentração maior em terminais (~43 checkpoints) e não há identificador único de viagem (`trip_id`) vinculado diretamente ao GPS, exigindo casamento por janela temporal ($\pm 45\text{ min}$).
* **Uso Recomendado na Gestão:** Utilizar o **$p90$ observado** por `linha × ponto × faixa horária` como indicador operacional primário, empregando o modelo preditivo como ferramenta complementar para dimensionamento preventivo de frota e *headway*.
* **Privacidade:** Identificadores individuais de veículos (`VEIC`) são utilizados exclusivamente no pareamento cinemático interno e suprimidos das camadas públicas de visualização.

### Próximos Passos (Roadmap)
1. **Reconstrução de Trajetórias por Trecho Viário:** Consolidar a validação piloto nos corredores *Estrada do Ganchinho* (suburbano) e *Paço da Liberdade / Rua José Loureiro* (central), com meta de $> 80\%$ de taxa de *snap* válido antes da escala para toda a rede.
2. **Integração com GTFS Oficial Vigente:** Incorporar feeds GTFS oficiais sincronizados exatamente com o calendário analisado para eliminar distorções de vigência de tabela.
3. **Estimativa Dinâmica de Tempo de Travessia:** Evoluir os perfis horários por trecho para predição operacional em tempo quase real.

---

## 9. Referências

* **Borges, J. C. N.; Lüders, R.; Silva, T.; Munaretto, A. (2023).** *Algoritmo para Detecção de Itinerários do Transporte Público Usando Dados de GPS dos Ônibus.* Anais do VII Workshop de Computação Urbana (CoUrb), SBC. DOI: `10.5753/courb.2023.739`.
* **Taparia, A. (2020).** *Bus Journey and Arrival Time Prediction based on Archived AVL/GPS data using Machine Learning.* MSc Thesis, University of Dublin, Trinity College.
* **Lin, W.-H.; Zeng, J.** *Real Time Bus Arrival Time Prediction with GPS Data.* Virginia Polytechnic Institute and State University (Center for Transportation Research).

---

## 10. Licença

Este projeto é distribuído sob a **Licença MIT** — consulte o arquivo [LICENSE](LICENSE) para mais detalhes.

* **Código-fonte e documentação:** Uso livre para fins acadêmicos, pesquisa e gestão pública, mediante atribuição de autoria.
* **Dados de telemetria e malha viária:** Oriundos de bases públicas de mobilidade urbana de Curitiba (URBS), sujeitos aos termos de uso da fonte original.
