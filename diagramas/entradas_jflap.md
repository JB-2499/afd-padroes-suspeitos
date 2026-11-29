# Entradas para testar no JFLAP (issue #9, T09)

Arquivo: `afd_exemplo.jff` (File > Open no JFLAP).
Padrões: `he`, `she`, `his`, `hers`. Alfabeto reduzido: `e h i r s`.

No JFLAP: *Input > Multiple Run* (ou *Step by State*) e compare com a tabela.
Um estado é final quando algum padrão **termina** nele; por isso o JFLAP
aceita a entrada se ela *termina* com um padrão. O `scanner` do projeto vai
além e registra o achado sempre que o AFD **passa** por um estado final.

| Entrada | Caminho | JFLAP deve | Padrões achados pelo código (offset do último byte) |
|---|---|---|---|
| `ε` (vazia) | q0 | REJEITAR | - |
| `h` | q0 → q1 | REJEITAR | - |
| `he` | q0 → q1 → q2 | ACEITAR | he@1 |
| `she` | q0 → q3 → q4 → q5 | ACEITAR | he@2, she@2 |
| `his` | q0 → q1 → q6 → q7 | ACEITAR | his@2 |
| `hers` | q0 → q1 → q2 → q8 → q9 | ACEITAR | he@1, hers@3 |
| `shers` | q0 → q3 → q4 → q5 → q8 → q9 | ACEITAR | he@2, she@2, hers@4 |
| `hishe` | q0 → q1 → q6 → q7 → q4 → q5 | ACEITAR | his@2, he@4, she@4 |
| `sh` | q0 → q3 → q4 | REJEITAR | - |
| `hi` | q0 → q1 → q6 | REJEITAR | - |
| `hh` | q0 → q1 → q1 | REJEITAR | - |
| `herss` | q0 → q1 → q2 → q8 → q9 → q3 | REJEITAR | he@1, hers@3 |
| `sheers` | q0 → q3 → q4 → q5 → q0 → q0 → q3 | REJEITAR | he@2, she@2 |
| `ssshe` | q0 → q3 → q3 → q3 → q4 → q5 | ACEITAR | he@4, she@4 |
