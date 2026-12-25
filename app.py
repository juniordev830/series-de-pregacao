'Distribua sermões em datas semanais e pule dias reservados para outras atividades.'

import re
from datetime import date, timedelta


def texto(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Use texto não vazio.")
    return value.strip()


def texto_exportavel(value, campo):
    normalizado = texto(value)
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]", normalizado):
        raise ValueError(f"{campo}: caracteres de controle inválidos.")
    try:
        normalizado.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError(f"{campo}: use texto válido em UTF-8.") from None
    return normalizado


def textos(items):
    if not isinstance(items, list):
        raise ValueError("Use uma lista de textos.")
    return [texto(item) for item in items]


def inteiro(value, minimo=0):
    if type(value) is not int or value < minimo:
        raise ValueError(f"Use um número inteiro a partir de {minimo}.")
    return value

def data_iso(value, campo):
    raw = texto(value)
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw):
        raise ValueError(f"{campo}: use uma data no formato AAAA-MM-DD.")
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError(f"{campo}: data inexistente no calendário.") from exc


def periodo_bloqueado(inicio, fim, *, campo=None):
    primeiro = data_iso(inicio, f"{campo}.inicio" if campo else "--bloquear-periodo início")
    ultimo = data_iso(fim, f"{campo}.fim" if campo else "--bloquear-periodo fim")
    if primeiro > ultimo:
        raise ValueError(f"{campo or '--bloquear-periodo'}: o início deve ser anterior ou igual ao fim.")
    return primeiro, ultimo


def periodos_do_arquivo(periodos):
    if not isinstance(periodos, list):
        raise ValueError("periodos_bloqueados: use uma lista de objetos.")
    for indice, periodo in enumerate(periodos, start=1):
        campo = f"periodos_bloqueados[{indice}]"
        if not isinstance(periodo, dict):
            raise ValueError(f"{campo}: use um objeto com inicio e fim.")
        for chave in ("inicio", "fim"):
            if not isinstance(periodo.get(chave), str) or not periodo[chave].strip():
                raise ValueError(f"{campo}.{chave}: use uma data no formato AAAA-MM-DD.")
        yield periodo_bloqueado(periodo["inicio"], periodo["fim"], campo=campo)


def run(data, *, bloqueios_extras=(), periodos_bloqueados=()):
    if not isinstance(data, dict):
        raise ValueError("A entrada deve ser um objeto JSON.")
    if not isinstance(data["mensagens"], list) or any(not isinstance(item, dict) for item in data["mensagens"]):
        raise ValueError("O campo mensagens deve ser uma lista de objetos.")
    atual = data_iso(data["inicio"], "inicio")
    try:
        intervalo = timedelta(weeks=inteiro(data["intervalo_semanas"], 1))
    except OverflowError as exc:
        raise ValueError("O intervalo excede o limite do calendário.") from exc
    bloqueios = {data_iso(dia, "bloqueios") for dia in textos(data["bloqueios"])}
    bloqueios.update(bloqueios_extras)
    periodos = sorted((*periodos_do_arquivo(data.get("periodos_bloqueados", [])), *periodos_bloqueados))
    indice_periodo = 0

    def bloqueada(dia):
        nonlocal indice_periodo
        while indice_periodo < len(periodos) and periodos[indice_periodo][1] < dia:
            indice_periodo += 1
        return dia in bloqueios or (
            indice_periodo < len(periodos) and periodos[indice_periodo][0] <= dia
        )

    agenda = []
    def proxima(dia):
        try:
            return dia + intervalo
        except OverflowError as exc:
            raise ValueError("A agenda ultrapassa o limite de datas suportado.") from exc

    for indice, item in enumerate(data["mensagens"]):
        if indice:
            atual = proxima(atual)
        while bloqueada(atual):
            atual = proxima(atual)
        prefixo = f"mensagens[{indice + 1}]"
        agenda.append({
            "data": atual.isoformat(),
            "titulo": texto_exportavel(item["titulo"], f"{prefixo}.titulo"),
            "referencia": texto_exportavel(item["referencia"], f"{prefixo}.referencia"),
        })
    return {"agenda": agenda, "ultima_data": agenda[-1]["data"] if agenda else None}


import argparse
from contextlib import nullcontext
import sys
from relatorio_csv import escrever_csv
import json
from pathlib import Path


def objeto_sem_campos_repetidos(pares):
    objeto = {}
    for chave, valor in pares:
        if chave in objeto:
            raise ValueError(f"Campo JSON repetido: {chave!r}.")
        objeto[chave] = valor
    return objeto


def rejeitar_constante_json(constante):
    raise ValueError(f"Constante numérica inválida em JSON: {constante}.")


MAX_JSON_BYTES = 1_000_000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entrada", help="Arquivo JSON com os dados ou - para a entrada padrão")
    formatos = parser.add_mutually_exclusive_group()
    formatos.add_argument("--csv", action="store_true", help="Exportar as datas e passagens da série em CSV")
    formatos.add_argument("--so-datas", action="store_true",
                          help="Exibir apenas as datas em JSON, sem títulos nem passagens")
    parser.add_argument("--desde", metavar="AAAA-MM-DD", help="Exibir datas a partir deste dia, inclusive")
    parser.add_argument("--ate", metavar="AAAA-MM-DD", help="Exibir datas até este dia, inclusive")
    parser.add_argument("--bloquear", action="append", default=[], metavar="AAAA-MM-DD",
                        help="Adicionar uma data bloqueada só nesta execução (repetível)")
    parser.add_argument("--bloquear-periodo", action="append", nargs=2, default=[],
                        metavar=("INÍCIO", "FIM"),
                        help="Reservar um período inclusivo só nesta execução (repetível)")
    args = parser.parse_args()

    try:
        bloqueios_extras = [data_iso(dia, "--bloquear") for dia in args.bloquear]
        periodos = [periodo_bloqueado(inicio, fim) for inicio, fim in args.bloquear_periodo]
        desde = data_iso(args.desde, "--desde").isoformat() if args.desde is not None else None
        ate = data_iso(args.ate, "--ate").isoformat() if args.ate is not None else None
        if desde is not None and ate is not None and desde > ate:
            raise ValueError("--desde deve ser anterior ou igual a --ate.")
        entrada = nullcontext(sys.stdin.buffer) if args.entrada == "-" else Path(args.entrada).open("rb")
        with entrada as source:
            raw = source.read(MAX_JSON_BYTES + 1)
        if len(raw) > MAX_JSON_BYTES:
            raise ValueError("JSON excede o limite de 1 MB.")
        data = json.loads(
            raw.decode("utf-8-sig"),
                object_pairs_hook=objeto_sem_campos_repetidos,
                parse_constant=rejeitar_constante_json,
            )
        if not isinstance(data, dict):
            raise ValueError("A entrada deve ser um objeto JSON.")
        result = run(data, bloqueios_extras=bloqueios_extras, periodos_bloqueados=periodos)
        if desde is not None or ate is not None:
            agenda = [item for item in result["agenda"]
                      if (desde is None or desde <= item["data"]) and (ate is None or item["data"] <= ate)]
            result = {"agenda": agenda, "ultima_data": agenda[-1]["data"] if agenda else None}
    except RecursionError:
        parser.exit(2, "O JSON tem níveis de aninhamento demais.\n")
    except (KeyError, TypeError, ValueError, UnicodeError, OSError) as exc:
        parser.exit(2, f"Erro nos dados ou na execução: {exc}\n")

    if args.so_datas:
        result["agenda"] = [{"data": item["data"]} for item in result["agenda"]]

    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    if args.csv:
        escrever_csv(result, sys.stdout)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

