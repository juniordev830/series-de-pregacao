# Engenharia reversa e estudo — Calendário de séries de pregação

## Objetivo e fluxo

Organização de séries de sermões e exportação de agenda. app.py monta o calendário e valida datas e bloqueios. exportar-agenda.mjs transforma a saída em calendário e relatorio_csv.py em visão tabular.

**Tecnologias identificadas** · Python, JavaScript, Node.js.

**Revisão de referência** · versão 0.1.1.

```mermaid
flowchart TD
    Input["Arquivo JSON"] --> CLI["app.py · main"]
    CLI --> Rules["app.py · run"]
    Rules --> Standard["Resultado da análise"]
    Standard --> CSV["relatorio_csv.py"]
    Standard --> ICS["exportar-agenda.mjs · valida e exporta ICS"]
```

## Mapa do código

| Caminho | Papel de leitura | Símbolos selecionados |
| --- | --- | --- |
| [app.py](../app.py) | Ponto de leitura para entrada ou composição | `texto`, `textos`, `inteiro`, `run`, `objeto_sem_campos_repetidos`, `rejeitar_constante_json`, `main` |
| [exportar-agenda.mjs](../exportar-agenda.mjs) | Implementação | `texto`, `linhasFisicas`, `calendario` |
| [relatorio_csv.py](../relatorio_csv.py) | Implementação | `celula`, `linhas`, `escrever_csv` |

## Roteiro de estudo e desenvolvimento

1. Comece pelo fluxo descrito acima e localize seus pontos de entrada no mapa. Acompanhe uma entrada válida até a transformação ou a resposta.
2. Abra um teste relacionado ao fluxo e descreva qual regra ele protege. Compare o tratamento esperado para entradas válidas, inválidas e nos limites.
3. Ao adicionar uma regra, determine qual módulo controla o dado e cubra o caso nesse nível. Em seguida, confira o efeito no comando, na API ou na interface de entrada.

**Pergunta de entrevista**

Como testaria uma sequência com duas datas não disponíveis e mudança de mês?

## Testes versionados

Arquivos para começar a leitura dos cenários de teste: [test_app.py](../test_app.py), [test_calendar_limits.py](../test_calendar_limits.py), [test_exportacao.py](../test_exportacao.py), [test_json_size_limit.py](../test_json_size_limit.py), [test_saida_csv.py](../test_saida_csv.py), [test_stdin.py](../test_stdin.py), [test_validation.py](../test_validation.py).

Os comandos e versões de runtime usados no CI ficam em [.github/workflows/testes.yml](../.github/workflows/testes.yml).

[Voltar ao README](../README.md).
