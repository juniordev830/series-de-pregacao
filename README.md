# Calendário de séries de pregação

**Navegação** · [Rodar](#rodar) · [Uso](#uso) · [Fontes e exemplos](#fontes-e-exemplos) · [Código e estudo](docs/ENGENHARIA_REVERSA.md)

Versão **0.1.1** — distribua sermões em datas semanais e pule dias reservados para outras atividades.

## Mapa de arquitetura

<!-- mapa-arquitetura: referencia-2026-12-17 -->

A CLI monta a agenda descontando os períodos indisponíveis. O CSV sai diretamente da CLI; um conversor separado em Node.js lê o relatório JSON e produz o calendário ICS.

```mermaid
flowchart TD
  subgraph APP["Componentes do projeto"]
    IN("Série de exemplo<br/>exemplo.json")
    CLI("Entrada e opções<br/>app.py · main")
    CORE("Datas e bloqueios<br/>app.py · run")
    OUT("Agenda JSON<br/>app.py · saída padrão")
    CSV("Relatório de mensagens<br/>relatorio_csv.py")
    ICS("Validação de relatório e calendário iCalendar<br/>exportar-agenda.mjs")
    IN -->|"fornece mensagens e datas"| CLI
    CLI -->|"aplica o calendário e os bloqueios"| CORE
    CORE -->|"produz a agenda padrão"| OUT
    CORE -->|"fornece mensagens para exportar"| CSV
    OUT -->|"passa a agenda pelo terminal"| ICS
  end
  classDef card fill:#f1f3ff,stroke:#8b80ad,color:#222440;
  class IN,CLI,CORE,OUT,CSV,ICS card;
  style APP fill:#e4e8fb,stroke:#9b8cba,color:#232642;
```

Código e exemplos: [`exemplo.json`](exemplo.json) · [`app.py`](app.py) · [`relatorio_csv.py`](relatorio_csv.py) · [`exportar-agenda.mjs`](exportar-agenda.mjs).

## Rodar

Na raiz do projeto, use Python 3.10 ou mais recente. A agenda em JSON ou CSV
não exige instalação de pacotes. Instale também Node.js 18 ou mais recente
para exportar para calendário e executar a suíte completa.

```bash
python app.py exemplo.json
python -m unittest discover -v
```

O exemplo agenda duas mensagens, em **6 e 20 de dezembro de 2026**, e
pula o dia 13, que está reservado. Para montar outra série, copie
`exemplo.json` para um novo arquivo e altere `inicio`, `intervalo_semanas`
e a lista `mensagens` (cada item tem `titulo` e `referencia`). Se houver
datas já reservadas, informe-as em `bloqueios` e passe o caminho da cópia
ao programa.

## Uso

Use datas no formato ISO AAAA-MM-DD. A série começa na data indicada, progride com a cadência escolhida em semanas e pula datas que coincidam com eventos.

Para mostrar ou exportar só um período, passe `--desde` e/ou `--ate`. Os
limites são inclusivos e não mudam o início nem os bloqueios da série. No JSON,
`ultima_data` é a última data exibida ou `null` se não houver mensagens no período.
As mesmas opções funcionam com `--csv` e com o JSON enviado ao conversor de calendário.

```sh
python app.py exemplo.json --desde 2026-12-13 --ate 2026-12-31
```

Para compartilhar só as datas, use `python app.py exemplo.json --so-datas`.
O JSON mantém `agenda` e `ultima_data`, mas cada mensagem exibe apenas
`data`, sem título nem passagem. Bloqueios e recortes continuam valendo.
Esse formato não combina com `--csv`; para gerar eventos com títulos e
passagens no calendário, use o JSON padrão.

Para testar reservas avulsas sem editar o JSON, repita
`--bloquear AAAA-MM-DD` para cada data. Essas datas se somam aos bloqueios
do arquivo durante a execução. Se você também usar `--desde` ou `--ate`,
o recorte é feito depois de calcular a agenda com todos os bloqueios.

Para reservar vários dias consecutivos, use `--bloquear-periodo INÍCIO FIM`
com datas AAAA-MM-DD. As duas pontas são inclusivas. Você pode repetir a
opção e combiná-la com `--bloquear`, inclusive quando as reservas se sobrepõem.
A série continua na cadência definida e o arquivo de entrada não é alterado.

```sh
python app.py exemplo.json --bloquear-periodo 2026-12-06 2026-12-20
```

Ao rodar o exemplo de bloqueio acima, as mensagens passam para
**27/12/2026 e 03/01/2027**. O dia 20 também fica de fora porque o fim
do período é inclusivo. O arquivo original não muda.

Para guardar períodos junto com a série, inclua o campo opcional
`periodos_bloqueados` no JSON de entrada. Cada objeto tem `inicio` e `fim`
no mesmo formato, ambos inclusivos:

```json
"periodos_bloqueados": [
  {"inicio": "2026-12-06", "fim": "2026-12-20"}
]
```

Esses períodos se somam aos dias de `bloqueios` e às reservas da linha de
comando. O formato dos relatórios não muda.

## Fontes e exemplos

Os exemplos incluem referências bíblicas, perguntas e anotações de demonstração. Consulte o texto e o contexto em uma [tradução publicada pela Sociedade Bíblica do Brasil](https://www.sbb.org.br/traducoes-da-biblia). Para aprofundar, o catálogo da [Nova Bíblia de Estudo Almeida](https://www.sbb.org.br/nova-almeida/biblias-de-estudo/biblia-de-estudo-almeida) e o do [Comentário Bíblico Pentecostal do Novo Testamento, CPAD](https://www.cpad.com.br/comentario-biblico-pentecostal-novo-testamento-/p) ajudam a identificar edições. Registre as páginas verificadas na sua própria consulta.

## Levar a agenda para o calendário

Com Python e Node.js 18 ou superior, execute os comandos abaixo em um terminal
Bash. O primeiro calcula as datas e aplica os bloqueios. O segundo lê o
relatório e gera um evento de dia inteiro por mensagem, com a passagem bíblica
na descrição.

```sh
demo_dir="$(mktemp -d)"
python app.py exemplo.json > "$demo_dir/agenda.json" &&
  node exportar-agenda.mjs < "$demo_dir/agenda.json" > "$demo_dir/serie.ics"
printf '%s\n' "$demo_dir/serie.ics"
```

Confira o arquivo no caminho exibido. Para experimentar a importação, use
um calendário de teste separado para não misturar as mensagens fictícias
com os seus compromissos.

## Exportação para planilha

Use `python app.py exemplo.json --csv > relatorio.csv` para exportar as datas e passagens da série. O CSV usa ponto e vírgula, conserva a ordem do relatório e inclui o cabeçalho mesmo quando a seleção está vazia. O JSON continua sendo a saída padrão.
Títulos e referências precisam ser representáveis em UTF-8. Se houver um
caractere incompleto, o programa indica o campo e a posição da mensagem
(a partir de 1), sem imprimir um relatório parcial. Acentos são preservados.

Também é possível encadear a ferramenta com outro comando usando `-` como entrada. Exemplo em um terminal Bash:

```bash
cat exemplo.json | python app.py -
```

## Código e roteiro de estudo

Como testaria uma sequência com duas datas não disponíveis e mudança de mês? O [guia de engenharia reversa](docs/ENGENHARIA_REVERSA.md) reúne o mapa dos módulos e uma pergunta técnica baseada no projeto.

Mantido por [João Junior](https://github.com/juniordev830).


## Segurança, pacote fonte e validação

O JSON original tem limite de 1 MB; o conversor ICS aceita até 8 MiB de
relatório (inclusive), considerando a expansão da saída JSON. Recusa
UTF-8 inválido e pares substitutos Unicode incompletos, sem reproduzir
trechos do relatório no diagnóstico de sintaxe. O calendário aceita anos
de 0001 a 9999; os campos de texto rejeitam controles ISO, salvo tabulação
e quebras de linha, e preservam acentos e emojis. CSV neutraliza marcadores
de fórmula mesmo após espaços ou BOM; importadores podem se comportar de
modo diferente, portanto importe campos não confiáveis como texto.

Com Python 3.10+ e Node.js 18+, gere e teste o pacote fonte local:

```sh
python tools/package_source.py
python tools/verify_source.py
python tools/benchmark.py
```

O ZIP inclui somente fontes, documentação, exemplos e testes explícitos,
não arquivos pessoais ou dependências instaladas. Duas construções
idênticas são comparadas e todas as verificações são executadas na extração.
O destino existente não é substituído. Para reverter, use uma cópia do
commit anterior em outra pasta, conservando as entradas originais. Nada
é enviado a serviços externos.

Medição local de domínio, Linux/Python 3.12.16, mediana de três rodadas
após uma de aquecimento, com 10/1.000/5.000 mensagens fictícias:
0,022/1,755/9,103 ms. Exclui leitura e escrita, não é teste de carga.

A aplicação opera em arquivos locais e não autentica, sincroniza nem
criptografa dados. Use diretórios privados e entradas regulares de confiança.
A saída pode conter títulos e referências; use `--so-datas` para compartilhar
somente datas. Redirecionamentos de terminal são responsabilidade do
usuário: escolha um novo destino para não sobrescrever exportações.
A importação em Google Calendar, Outlook ou Apple Calendar não foi
testada. O exemplo contém apenas títulos e referências, sem texto editorial.
Não existe licença autoral declarada; o pacote serve à validação privada
pelo mantenedor, sem autorização documentada de redistribuição comercial.
Veja o [histórico](CHANGELOG.md).
