🚌 Telemetria de Ônibus de Curitiba
Os ônibus de Curitiba estão passando no horário? Onde e quando atrasam mais?

Este projeto cruza o GPS da frota de ônibus de Curitiba com a tabela oficial de horários da URBS para medir a pontualidade do transporte coletivo em três momentos: março de 2017, agosto de 2023 e setembro de 2026.

🔗 Veja o site: lilian-retori.github.io/telemetria

👩‍💻 Autora: Lilian Retori · Space Tech Bootcamp - Projeto Final

O que o projeto mostra
A pontualidade melhorou até 2023 e piorou um pouco em 2026. Em 9 de cada 10 passagens, o atraso foi de até 5,0 min em 2017, 4,5 min em 2023 e 6,0 min em 2026.

A maioria dos ônibus passa perto do horário. O atraso mediano é zero nos três períodos. O problema está nos casos extremos.

Alguns pontos concentram os piores atrasos. No pico da tarde (17h–19h) de 2026, três pontos passam de 29 min de atraso (9 em cada 10 passagens): Vila Marqueto (linha 825), Rua Paulo Gorski e Praça Tiradentes (linha 865). São linhas de baixa frequência, em que o atraso reflete o descasamento com a tabela mais do que o trânsito.

É possível prever parte dos atrasos antes da partida. O modelo acerta os problemas que se repetem, mas ainda erra os novos.

| Período  | Dias analisados | Atraso em 9 de cada 10 passagens | Cobertura do GPS |
| -------- | --------------- | -------------------------------- | ---------------- |
| Mar/2017 | 22              | 5,0 min                          | 50,4%            |
| Ago/2023 | 28              | 4,5 min                          | 78,4%            |
| Set/2026 | 29              | 6,0 min                          | 76,0%            |

Valores para dias úteis. A cobertura de 2017 é menor, então comparações com esse ano pedem cautela.

Por que isso importa
Um ônibus imprevisível desestimula o uso do transporte público. Saber onde e quando ele atrasa ajuda a decidir onde colocar faixa exclusiva, ajustar tabelas de horário e reforçar linhas.

O projeto se conecta a três Objetivos de Desenvolvimento Sustentável da ONU:

ODS 11: Cidades e Comunidades Sustentáveis (meta 11.2: transporte público acessível e eficiente)
ODS 9: Indústria, Inovação e Infraestrutura (uso de dados abertos e ferramentas de baixo custo)
ODS 13: Ação Climática (menos tempo de ônibus parado, transporte público mais atrativo que o carro)

Como funciona (em linguagem simples)
1. Limpar o GPS. Descartamos sinais claramente errados (posições repetidas, saltos impossíveis, velocidades irreais).
2. Achar quando o ônibus esteve em cada ponto. Registramos cada passagem real do ônibus por um ponto de controle.
3. Casar passagem real com horário previsto. Cada horário da tabela é ligado a uma única passagem real, de forma que nenhum ônibus seja contado duas vezes.
4. Medir o atraso e mapear os gargalos. Calculamos o atraso de cada passagem e destacamos os pontos mais críticos.
5. Prever o atraso. Um modelo de aprendizado de máquina estima o atraso extremo esperado antes da partida, usando só informações conhecidas de antemão (linha, ponto, horário, tipo de dia).

Lentidão no mapa
Além da pontualidade, o projeto mapeia onde os ônibus andam devagar (abaixo de 15 km/h) usando 31 dias de GPS (set/out de 2026). Ele separa paradas normais de embarque dos gargalos de verdade, olhando a distância até o ponto de parada mais próximo. Resultado: dias úteis têm mais lentidão (26,9% dos trechos) do que sábados (23,3%) e domingos (20,3%), e bairros afastados, como Ganchinho e Umbará, sofrem tanto quanto o centro.

Explore o projeto
- 🌐 Site interativo: KPIs por período, mapa de gargalos e gráficos → abrir
- 📄 Artigo (2 páginas), slides e roteiro de apresentação: pasta artigo/
- 🗺️ Mapa de baixa velocidade: gerado em outputs/maps/mapa_baixa_velocidade.html ao rodar o pipeline

Como rodar
Você precisa de Python 3.10 ou superior.
# 1. Crie e ative um ambiente virtual
python -m venv .venv
# Windows: .venv\Scripts\activate    |    Linux/macOS: source .venv/bin/activate

# 2. Instale as dependências
pip install -e ".[dev]"      # ou: pip install -r requirements.txt

# 3. Coloque o arquivo de telemetria em data/raw/ e execute
telemetria-pipeline

Os resultados (tabelas, figuras e mapas) são salvos na pasta outputs/. Para rodar os testes: pytest -q.

Estrutura do repositório
telemetria/
├── docs/        → site publicado (GitHub Pages)
├── artigo/      → artigo, slides e roteiro de fala
├── notebooks/   → análises exploratórias
├── scripts/     → coleta, cruzamento com a tabela e geração dos dados do site
├── src/         → código principal do pipeline
├── tests/       → testes automatizados
├── data/        → dados brutos (não vão para o Git)
└── outputs/     → tabelas, figuras e mapas gerados


O que os resultados não dizem
Para ser honesto sobre o alcance do trabalho:

- A medição cobre os pontos de controle (a maioria em terminais), não o trajeto inteiro de cada linha.
- Velocidade baixa indica retenção, mas não prova sua causa.
- O modelo foi testado em um único mês (setembro de 2026) e melhora a previsão em apenas 2,4% sobre o histórico, porque os atrasos extremos são raros.
- Em linhas de baixa frequência, não dá para separar atraso real de tabela desatualizada.
- Os dados de veículos são usados só internamente e não aparecem nas visualizações públicas.

Próximos passos
- Medir também os pontos intermediários, não só os terminais.
- Identificar cada viagem individualmente.
- Incluir mais meses e o GTFS oficial correspondente a cada período.
- Conferir em campo o ponto mais crítico (linha 865, no pico da tarde).

Licença
Código e documentação sob Licença MIT (veja LICENSE): uso livre para fins acadêmicos, pesquisa e gestão pública, com atribuição. Os dados de telemetria e malha viária vêm de bases públicas da URBS e seguem os termos de uso da fonte original.
