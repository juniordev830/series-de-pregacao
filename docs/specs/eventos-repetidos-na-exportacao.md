# Identidade de eventos na exportação iCalendar

A exportação local não deve emitir dois eventos independentes com o
mesmo UID. Quando data, título e referência coincidirem em mais de
um item, encerrar com status 2, indicar as duas posições na lista
(a partir de 1) e não emitir nenhum calendário parcial.

Eventos distintos podem compartilhar a data. Após corrigir a lista,
exportar normalmente, com os mesmos UIDs anteriores e na ordem de
entrada. Nenhuma mudança no gerador de agenda, bloqueios ou CSV.
