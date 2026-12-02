# Relatório Final do Projeto (TDSP)

**Projeto:** Radar Solar Municipal
**Autor:** Rafael Celestino Tomiazi
**Disciplina:** Projeto de Bloco, Inteligência Artificial Aplicada, Instituto Infnet
**Professor:** Renan Silva Santos
**Data:** 2 de dezembro de 2026 (entrega final)

Este é o artefato de encerramento do TDSP, a fase Customer Acceptance, que no Project Charter estava como "a fazer". Aqui eu junto o que o projeto virou do TP1 até a entrega final, comparo as metas que eu defini com o que consegui medir e aponto onde cada item pedido está no repositório.

## 1. O problema e a solução

A ANEEL publica todos os empreendimentos de micro e minigeração distribuída do país: 4,67 milhões de registros, 51,6 GW, 99,41% solar. O dado é aberto, mas vem num Parquet de 101 MB com 31 colunas técnicas, e o gestor de uma prefeitura pequena não tem equipe para abrir isso.

Eu entrei no projeto achando que ia mapear municípios sem energia solar. Processei a base e achei só 4 municípios sem nenhum empreendimento. Isso me fez mudar a pergunta: o problema não é ausência, é intensidade. Os 10% de municípios com mais potência concentram 58,7% do total, e o município no percentil 90 tem mais de seis vezes a potência do mediano.

A solução que eu construí tem quatro partes que conversam entre si. Primeiro eu coletei os dados da web: as APIs da ANEEL e do IBGE para empreendimentos, municípios e população, o scraping das notícias da ANEEL com Beautiful Soup e o scraping da página dinâmica do ONS com Selenium. Em cima disso eu fiz o dashboard em Streamlit, com 10 páginas no menu, filtros que valem em todas elas, nuvem de palavras, rankings, comparação de municípios e upload e download de CSV. Depois eu montei a API em FastAPI, com 9 rotas documentadas no Swagger, Response Models e erros HTTP padronizados, e o próprio app consome essa API. Por último eu integrei o LLM local, o Qwen2.5-0.5B-Instruct, que escreve a ficha do município em linguagem simples, resume e tria as notícias da ANEEL e gera um boletim do período. Em todos esses textos o dado de origem aparece ao lado, e eu confiro os números que o modelo cita.

## 2. O ciclo completo de Ciência de Dados

Usei o TDSP para organizar o projeto e o repositório, e o CRISP-DM para guiar o ciclo analítico. A tabela abaixo é a versão final da seção 7 do Project Charter.

| Fase (CRISP-DM / TDSP) | O que eu fiz | Onde está |
|---|---|---|
| Entendimento do negócio / Business Understanding | Defini o problema, o público (gestor municipal sem equipe de dados), as metas e os ODS. Depois de ver o dado, troquei a hipótese de "vazios" por "intensidade" | `Docs/Project/project_charter.md` |
| Entendimento dos dados / Data Acquisition & Understanding | Coletei cinco fontes por API e scraping, inspecionei cada uma e documentei dicionário, limitações e o que descartei por privacidade | `Code/DataAcquisition/`, `Docs/DataReport/data_summary_report.md` |
| Preparação dos dados | Agreguei os 4,67 milhões de registros por município, juntei com a malha do IBGE para incluir quem não tem empreendimento e não li as colunas de dado pessoal | `Code/DataPreparation/processa_dados.py` |
| Modelagem / Modeling | Indicadores municipais (potência, quantidade, média, percentil, posição na UF) e, a partir do TP4, o LLM local com prompts de papel, formato fechado e restrição de fonte | `Code/API/llm_local.py`, `Code/LLM/resumo_lote_noticias.py`, `Docs/Project/integracao_llm.md` |
| Avaliação | Conferi números do LLM contra o texto de origem, comparei a classe do LLM com a regra de palavras-chave e medi as metas da seção 3 deste relatório | `Docs/LLM/testes_api_llm.json`, página Resumo das notícias (IA) |
| Implantação / Deployment | Dashboard publicado no Streamlit Community Cloud, API FastAPI que sobe junto com o app e código versionado no GitHub com tags por entrega | `app.py`, `paginas/`, `Code/API/api.py` |
| Aceite / Customer Acceptance | Este relatório: metas contra resultados, impacto ESG/ODS, limites e próximos passos | este arquivo |

O ponto do ciclo que mais me ensinou foi a volta do entendimento dos dados para o entendimento do negócio. Se eu tivesse seguido a hipótese inicial, o painel ia mostrar 4 municípios e mais nada.

## 3. Metas e resultados

As metas são as da seção 4 do Project Charter. Medi de novo em 02/12/2026, sobre os arquivos versionados no repositório.

| Meta | Resultado medido | Situação |
|---|---|---|
| Cobrir os 5.571 municípios do IBGE | 5.571 em `cobertura_municipios.csv` (5.567 com GD e 4 sem nenhum empreendimento) | Atingida |
| Zero registro perdido no processamento | A soma de empreendimentos nos municípios dá 4.673.267, o total da base da ANEEL | Atingida |
| Zero coluna de dado pessoal no processado | Titular, CPF/CNPJ e CEP não são nem lidos do Parquet | Atingida |
| Painel carregando em menos de 3 segundos | Primeira abertura: 6,8 s, porque inclui importar as bibliotecas e subir a API. Depois disso, com o cache, cada interação roda em 0,04 s | Parcial: atingida depois da primeira carga |
| Data de referência do dado sempre visível | Aparece no topo de todas as páginas, com aviso quando vem do cache local | Atingida |
| Texto completo de todas as notícias da listagem pública | 83 de 83 notícias com texto completo | Atingida |
| Arquivo enviado pelo usuário nunca quebra o painel | Arquivo inválido gera mensagem; linhas com código errado ou repetido são descartadas com aviso | Atingida (print `05_upload_base_combinada.png`) |
| Painel acessível sem instalar nada | Publicado no Streamlit Community Cloud | Atingida |
| Instalação do zero sem conflito | `pip install -r requirements.txt` e `pip check` num ambiente virtual limpo | Atingida (testado de novo em 02/12) |
| API sem erro 500 para os 5.571 municípios | Código inexistente devolve 404, entrada inválida 422, modelo fora 503, tempo esgotado 504 | Atingida (18 de 18 testes em `testa_api_llm.py`) |
| Um passo só para ver a API | `streamlit run app.py` sobe a API numa thread | Atingida |
| LLM: menos texto para o gestor ler (TP5) | 72 de 83 notícias resumidas, de 18.965 para 2.343 palavras (88% a menos) | Atingida |
| LLM: sem número inventado (TP5) | 94% dos resumos sem nenhum número fora da notícia original; os outros 6% aparecem com aviso na tela | Atingida, com aviso nos casos restantes |

A meta de tempo eu deixei como parcial de propósito. O número de 3 segundos vale para quem já está usando o painel, mas a primeira abertura passa disso. Na nuvem ainda soma o tempo de o Streamlit Cloud "acordar" o app quando ele fica parado.

## 4. Como a solução resolve o problema e o impacto em ESG e ODS

O gestor municipal precisava de duas coisas que não conseguia ter: saber onde o município dele está em energia solar comparado aos vizinhos, e acompanhar o que a ANEEL decide sem ler dezenas de notícias técnicas.

Na página Municípios e na ficha gerada pelo LLM, o gestor vê em linguagem simples a posição do município na UF e no Brasil e quanto falta para chegar na mediana. É um argumento com número para propor um programa de incentivo. No resumo das notícias eu cortei 88% do texto e marquei quais notícias mexem com quem tem ou quer energia solar, sempre com o link da fonte. E a API e o upload deixam um sistema ou uma planilha da prefeitura usar os mesmos indicadores sem passar pela tela.

| Pilar ESG / ODS | Como o projeto contribui |
|---|---|
| Ambiental, ODS 7, meta 7.2 | Dá visibilidade a onde a renovável distribuída cresce e onde está atrás, que é o primeiro passo para direcionar incentivo |
| ODS 10 | Mostra a concentração (58,7% da potência em 10% dos municípios) e um indicador por habitante, que tira a vantagem das capitais grandes |
| ODS 11 | O recorte é municipal porque a decisão de incentivo é municipal |
| ODS 13 | Mais GD solar substitui geração fóssil; o painel mostra também, com o ONS, quanto a GD gera de fato num momento |
| Governança, ODS 16, meta 16.6 | Dado público tratado sem expor dado pessoal, e regulação traduzida com a fonte ao lado |

## 5. Onde está cada item pedido

| Item | Onde ver |
|---|---|
| Problema, metas e fontes de dados | Project Charter (seções 1, 4 e 6), Data Summary Report (seção 1) e este relatório |
| Git e documentação do ambiente, com problemas de deploy antecipados | README (Como rodar e Deploy), `requirements.txt` com faixas de versão, `.gitignore` do Parquet de 101 MB, pasta `paginas/` em vez de `pages/` (explicado no README), fallback para `Sample_Data/` e cache local quando a API da ANEEL não responde |
| Visualizações dinâmicas: nuvem de palavras e estatísticas | Páginas Notícias ANEEL (nuvem, termos mais frequentes, por categoria e mês), Panorama e Municípios |
| Cache e estado de sessão | `st.cache_data`/`st.cache_resource` nas cargas, na API da ANEEL e na nuvem; `st.session_state` nos filtros, no histórico de consultas e no arquivo enviado |
| Upload e download de arquivos | Página Seus dados (upload validado e base combinada para baixar) e downloads em CSV nas páginas Municípios, Notícias e Geração agora |
| Menu de navegação multipágina | `st.navigation` em `app.py`, com seções Análise, Dados coletados, Inteligência artificial e Projeto |
| API em FastAPI documentada e integrada | `Code/API/api.py`, Swagger em `/docs`, página Consulta via API |
| Scraping ético de páginas dinâmicas | `scraping_noticias.py` (Beautiful Soup, User-Agent identificado, pausa entre requisições, `robots.txt` conferido) e `scraping_ons_selenium.py` (página montada por JavaScript) |
| Integração local do LLM: ambiente, bibliotecas e ajustes de hardware | `Docs/Project/integracao_llm.md`, seções 2 e 4 |
| Response Models e tratamento de erros HTTP | Classes Pydantic e handlers em `Code/API/api.py`; tabela de erros na seção 4.5 de `integracao_llm.md` |
| Justificativa da escolha do LLM | `integracao_llm.md`, seção 3: nove candidatos comparados por desempenho, custo computacional e acessibilidade |
| LLM alinhado ao objetivo e dashboard com os resultados | Páginas IA local (LLM) e Resumo das notícias (IA) |
| Project Charter e Data Summary Report atualizados | `Docs/Project/project_charter.md` e `Docs/DataReport/data_summary_report.md` |

## 6. Para rodar localmente na correção

```bash
git clone https://github.com/RafaelTomiazi/radar-solar-municipal.git
cd radar-solar-municipal
python -m venv .venv
.venv\Scripts\activate            # Windows (no Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
streamlit run app.py
```

O app abre sem rodar nenhum script antes, porque os dados processados estão versionados. A API sobe junto, na porta 8000, com o Swagger em http://localhost:8000/docs.

Para as páginas com LLM gerando texto na hora (opcional; a página Resumo das notícias funciona sem isso):

```bash
pip install -r requirements-llm.txt --extra-index-url https://download.pytorch.org/whl/cpu
```

Na primeira chamada o modelo (~950 MB) é baixado da HuggingFace. Precisa de uns 2 GB de RAM livres e não precisa de GPU.

## 7. Limites e próximos passos

O modelo de 0,5B resume bem, mas tem viés para a classe mais comum: ele colocou 67 das 72 notícias em "afeta o consumidor". Por isso hoje a classe serve como triagem grosseira, e quem entrega valor é o resumo. Numa máquina com mais memória, a variável `RADAR_LLM_MODELO` troca para o Qwen 1.5B sem mexer no código.

A comparação com a regra de palavras-chave mede concordância, não acerto. O próximo passo que eu quero fazer é rotular à mão uma amostra de notícias e medir precisão e revocação. A base de notícias também ficou curta, com 83, porque o período eleitoral escondeu as antigas, então vale rodar o scraping de novo depois dele.

Uma coleta do ONS é uma fotografia de um momento. Coletando em vários horários eu conseguiria mostrar a curva diária da MMGD. O Q&A usando as rotas da API como ferramentas ficou de fora porque o modelo de 0,5B é fraco em usar ferramentas, e com um modelo maior ele é a evolução natural do painel. Por fim, o aceite aqui foi contra as metas que eu mesmo defini, e o ideal é testar o painel com uma secretaria municipal de verdade.
