# Arquitetura

Documento vivo; detalhado a cada marco.

```
radar-diario-moc/
  backend/src/radar/
    coleta/       índice de edições, download com cache
    extracao/     PDF → blocos de texto com coordenadas, ordem de leitura
    segmentacao/  blocos → atos            (Marco 1)
    ia/           classificação e extração (Marco 4)
    api/          FastAPI                  (Marco 2)
    alertas/      e-mail/Telegram          (Marco 5)
    db/           modelos e migrações      (Marco 2)
  backend/tests/fixtures/  HTML e PDFs reais pequenos
  frontend/       React + TS               (Marco 3)
  avaliacao/      conjunto rotulado e métricas
  infra/          deploy
  docs/
```

Fluxo: coletor → PDFs em disco/S3 → extração → segmentação → PostgreSQL → IA → API → front e alertas.
