# Bloqueios avulsos de agenda

Para simular uma alteração de calendário sem editar o arquivo, a CLI aceita
`--bloquear AAAA-MM-DD` mais de uma vez.

- As datas avulsas se somam aos bloqueios do JSON e duplicatas não mudam
  o resultado. A agenda mantém a cadência e pula as datas bloqueadas.
- Os bloqueios valem apenas nesta execução, em arquivo ou stdin. JSON e CSV
  mantêm o formato; `--desde` e `--ate` continuam filtrando após o cálculo.
- Data avulsa inválida retorna código 2, identifica `--bloquear` e não
  produz saída parcial. Sem a opção, o comportamento anterior permanece.
