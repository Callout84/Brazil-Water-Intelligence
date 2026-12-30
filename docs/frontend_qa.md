# Frontend AQUA NEXUS v1.1 — validação da evolução visual

Os testes da v1.0 ficam preservados no pacote original. Este arquivo remete exclusivamente à nova maquete e à execução v1.1.

- Implementação, semântica e otimizações: [visual_v1.1.md](visual_v1.1.md).
- Integridade do payload, bibliotecas, núcleo analítico e compilação isolada: [qa_integridade_v11.json](qa_integridade_v11.json).
- Testes reais de navegador em Chromium 131: [qa_dashboard_independent.json](qa_dashboard_independent.json).
- Relatório consolidado: [homologacao.md](homologacao.md).
- Capturas reais: arquivos `assets/qa_*.png`; demonstração: `assets/AQUA_NEXUS_Demo.gif`, `assets/AQUA_NEXUS_Demo.mp4`.

## Reexecutar
```sh
python -m playwright install chromium
python scripts/qa_dashboard.py
python tests/qa_frontend_responsive.py
```
Para uma distribuição portátil, configure `CHROMIUM` e `LD_LIBRARY_PATH` para seu ambiente. O teste executado utiliza WebGL via SwiftShader (software), não GPU dedicada.

## Semântica
A barragem é genérica. O percentual observado controla a altura visual normalizada, nunca a cota em metros. Ausência de observação não significa zero. As cascatas e ondas são ilustrativas e não revelam vazões, operação de comportas ou telemetria. O modelo preditivo permanece restrito ao agregado de Cantareira.
