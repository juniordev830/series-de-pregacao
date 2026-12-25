import { createHash } from 'node:crypto';
import { readSync } from 'node:fs';

const MAX_REPORT_BYTES = 8 * 1024 * 1024;

// Read no more than one byte past the limit, even for piped input.
function readReport() {
  const chunks = [];
  let total = 0;
  while (total <= MAX_REPORT_BYTES) {
    const chunk = Buffer.allocUnsafe(Math.min(65536, MAX_REPORT_BYTES + 1 - total));
    const size = readSync(0, chunk, 0, chunk.length, null);
    if (size === 0) break;
    chunks.push(chunk.subarray(0, size));
    total += size;
  }
  if (total > MAX_REPORT_BYTES) throw new Error('Relatório excede o limite de 8 MiB.');
  try {
    const text = new TextDecoder('utf-8', { fatal: true }).decode(Buffer.concat(chunks, total));
    return JSON.parse(text);
  } catch {
    // Parser errors may attach the original, potentially private input.
    throw new Error('Relatório JSON ou UTF-8 inválido.');
  }
}

function texto(valor) {
  if (typeof valor !== 'string' || !valor.trim() ||
      /[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f-\u009f\ud800-\udfff]/u.test(valor)) {
    throw new Error('Título ou referência inválida.');
  }
  return valor.replace(/\\/g, '\\\\').replace(/\r\n|\r|\n/g, '\\n')
    .replace(/,/g, '\\,').replace(/;/g, '\\;');
}

function linhasFisicas(linha) {
  const partes = [];
  let atual = '';
  let bytes = 0;
  for (const caractere of linha) {
    const tamanho = Buffer.byteLength(caractere);
    if (bytes + tamanho > 75) {
      partes.push(atual);
      atual = ' ';
      bytes = 1;
    }
    atual += caractere;
    bytes += tamanho;
  }
  partes.push(atual);
  return partes;
}

function calendario(relatorio) {
  if (!Array.isArray(relatorio?.agenda)) throw new Error('O relatório deve conter uma agenda.');
  const revisao = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d{3}/, '');
  const linhas = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Series de Pregacao//Agenda//PT-BR'];
  const primeiraOcorrencia = new Map();
  for (const [indice, evento] of relatorio.agenda.entries()) {
    if (!evento || typeof evento !== 'object' || Array.isArray(evento)) {
      throw new Error('Evento inválido.');
    }
    const { data, titulo, referencia } = evento;
    if (typeof data !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(data) || data.startsWith('0000-')) {
      throw new Error('Data fora do formato AAAA-MM-DD.');
    }
    const instante = new Date(data + 'T00:00:00Z');
    if (Number.isNaN(instante.valueOf()) || instante.toISOString().slice(0, 10) !== data) {
      throw new Error('Data inexistente no calendário.');
    }
    const resumo = texto(titulo);
    const passagem = texto(referencia);
    const id = createHash('sha256').update(JSON.stringify([data, titulo, referencia])).digest('hex');
    const posicao = indice + 1;
    if (primeiraOcorrencia.has(id)) {
      throw new Error(
        'Evento ' + posicao + ': repetido; primeira ocorrência no evento ' +
          primeiraOcorrencia.get(id) + '.',
      );
    }
    primeiraOcorrencia.set(id, posicao);
    linhas.push('BEGIN:VEVENT', 'UID:' + id + '@series-de-pregacao',
      'DTSTAMP:' + revisao, 'DTSTART;VALUE=DATE:' + data.replace(/-/g, ''),
      'SUMMARY:' + resumo, 'DESCRIPTION:' + passagem, 'END:VEVENT');
  }
  linhas.push('END:VCALENDAR');
  return linhas.flatMap(linhasFisicas).join('\r\n') + '\r\n';
}

try {
  const relatorio = readReport();
  process.stdout.write(calendario(relatorio));
} catch (erro) {
  process.stderr.write('Erro ao exportar a agenda: ' + erro.message + '\n');
  process.exitCode = 2;
}
