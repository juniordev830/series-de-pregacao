# Histórico

## 0.1.1

- Limita o conversor de relatórios a 8 MiB e rejeita UTF-8 inválido,
  Unicode incompleto, controles de terminal e ano zero.
- Não inclui trechos de JSON malformado nos diagnósticos do conversor.
- Neutraliza marcadores de fórmula CSV após BOM e aceita texto Unicode válido.
- Valida pacote de código-fonte reproduzível em extração independente.
