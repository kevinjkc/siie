# Changelog — SIEE

Uma nota sobre referências: este arquivo descreve o comportamento do produto.
Números de registro de decisão, nomes de documentos internos e caminhos de
repositório privado não são publicados; os detalhes técnicos correspondentes
estão no repositório privado de engenharia. Identificadores citados
(`inv_…`, `rf…`) são dados públicos do próprio projeto: inventário provisório de
skills e desfechos de execução. Nenhum identifica pessoa, máquina ou caminho.

## 1.6.2 — 2026-12-08

Preparada em 2026-12-07; publicada em 2026-12-08. O drift de catálogo local
medido em 2026-12-07 está em docs/30 e não bloqueia esta versão.

Fecha o ciclo que a 1.6.1 abriu: pela primeira vez um gate prova que a árvore
julgada é a árvore publicada, e que essa prova não depende de como o clone foi
configurado.

### Adicionado
- Gate de paridade verificável **sem tooling de engenharia**. O pacote publicado
  carrega `MANIFEST.json` (caminho → sha256 de cada arquivo) e zero ferramentas de
  build; o verificador lê o manifesto e julga o checkout contra ele. Quando
  `build-public.py` está presente, o mesmo verificador roda o builder e compara
  byte a byte, além dos hashes (`--hashes-only` para o caso em que o
  `installed-layout` do mesmo commit já passou). Antes disso, o job de paridade
  tentava usar `tools/build-public.py` em todo push do repositório público, onde
  ele nunca existe: o gate morria na importação.
- `.gitattributes` no bundle publicado: `* text=auto eol=lf`, `*.yml eol=lf`,
  `*.ps1 eol=crlf`. Sem ele, nada normalizava o fim de linha no checkout.
- Modelo de execução `siie.execution_event/1` em
  `telemetry/execution_events.jsonl`, com quatro eventos
  (`skill_invoked`, `skill_completed`, `skill_failed`, `run_completed`) e schema
  extensível. `event_id` é derivado do conteúdo: reenviar o mesmo fato não
  duplica a linha, a ingestão é idempotente.
- `outcome invoke <run_id> skill=<id> [step=…]` e
  `outcome skill <run_id> skill=<id> status=success|failure [evidence=…]`
  registram o que de fato foi chamado.

### Corrigido
- **Atribuição honesta.** A confiabilidade por skill atribuía o resultado a toda
  skill **planejada**: um plano com 16 skills e duas executadas creditava as 16.
  Agora só skill com `skill_invoked` tem taxa, e `skill_failed` conta como falha
  daquela skill. Outcome sem eventos fica `unattributed` — desconhecido, nunca 0
  e nunca sucesso. Medido: `attribution: attributed=0 unattributed=2` (os dois
  outcomes existentes foram gravados antes de existir evento; os registros não são
  reescritos nem reinterpretados). Ocupação produtiva segue `n=0` e o relatório
  diz que não sabe, em vez de inventar taxa.
- `--version` e `--help` não escrevem **nada**, em nenhuma árvore. Semeavam
  `data/` e `workflows/` antes de interpretar o argumento: numa home vazia criavam
  23 arquivos para responder uma pergunta sobre o programa. A causa era a
  resolução do léxico no nível do módulo, antes de `main()` ler `argv`; a camada
  semântica passou a carregar sob demanda e um comando que realmente precisa do
  léxico falha nomeando os dois caminhos procurados, sem responder plano falso.
- Defeito de portabilidade do `selftest16` no Windows: o runner entrega `TEMP`
  como nome curto 8.3 (`RUNNER~1`) e o motor reporta o caminho resolvido
  (`runneradmin`) — mesmo diretório, duas grafias, e a asserção comparava a string
  crua. A verificação passou a aceitar as duas formas. Só apareceu porque a
  cobertura do layout instalado deixou de ser inalcançável neste mesmo ciclo.
- Defeito de portabilidade do `selftest16` no bundle: um bloco dependia do
  catálogo de skills do host. O teste agora constrói sua própria fixture e é
  autocontido, então roda igual no clone e no pacote publicado.
- Contagem de verificações da suíte de 1.6 em `SKILL.md` estava em 48; são 68.
- O verificador de paridade não é mais refém do clone: normaliza `\r\n` → `\n`
  antes de hashear, e a mensagem de divergência distingue `content differs from
  the manifest` de `only the line endings differ (CRLF checkout; content is
  identical)`. Um `FAIL` que não separa as duas coisas custa uma sessão inteira
  de diagnóstico.

- **Diagnóstico do menu `/skill:<nome>`.** O menu do app não lê o disco: vem da
  resposta `skills/list` do app-server e é filtrada no cliente por
  `enabled && userInvocable !== false`, com deduplicação por nome. Medido com o
  app aberto, o ledger do host registra `failed to scan skill path … (os error
  1450)` — `ERROR_FILE_SYSTEM_QUOTA_EXCEEDED` — em
  `~/.agents/skills/skill-doctor` e em
  `performance-profiling/references/energy-diagnostics.md` com a máquina em 100%
  de CPU e 0,8 GB livres de 9,8 GB: o que a varredura não lê sai da lista mesmo
  com o arquivo íntegro. Somam-se duas causas já visíveis no ledger: escolha de
  fonte de skills por thread (raízes de plugin não contêm as skills locais) e
  567 metadados descartados por `openai.yaml` inválido
  (`unknown variant CHAT`). Não há teto de itens nem de tokens no caminho: o
  filtro do cliente usa `limit = Infinity`.

### Alterado
- O CI do repositório público ganhou o job `parity` (exige push manual do
  workflow: o token do ambiente não tem escopo `workflow`) e o `release-gate` usa
  `--hashes-only`.

### Lição registrada: medir, não presumir
- Três defeitos desta sessão só apareceram porque foram medidos em vez de
  presumidos, e cada um era invisível de dentro do ambiente que o autor
  considerava "o produto":
  1. `--version` respondia diferente no checkout e na árvore instalada;
  2. `file_count` do inventário discordava do que o motor enumerava, porque
     medições do "mesmo" objeto usavam réguas diferentes;
  3. o mesmo commit julgava verde com `core.autocrlf=false` e vermelho com
     `core.autocrlf=true`, porque o manifesto hashava LF e o verificador comparava
     os bytes do working copy. O `.gitattributes`, que normaliza a linha, não
     estava no bundle.
  Nenhum desses falhava um teste; todos tinham teste ao redor. A regra que fica:
  um número reportado sem a régua que o produziu não é evidência, e uma suíte
  verde só prova o ambiente em que rodou — clone, instalação, árvore de trabalho e
  artefato publicado são quatro evidências distintas (`docs/30`).
## Não publicada — correções 1.6.x (rascunho absorvido pelo 1.6.2)

### Corrigido
- `--version` e `--help` semeavam `data/` e `workflows/` antes de interpretar o
  argumento: numa home vazia criavam 23 arquivos para responder uma pergunta
  sobre o programa. Agora não escrevem **nada**, em nenhuma árvore. A semeadura é
  inicialização e pertence a executar o motor, não a perguntar o que ele é.
- O léxico era lido na importação, então uma instalação sem `data/` nem
  `workflows/` abortava com `lexicon.json not found` antes de qualquer comando —
  inclusive `--version`. A camada semântica passou a carregar sob demanda
  (`_semantic()`): o diagnóstico responde sempre, e um comando que realmente
  precisa do léxico falha nomeando os dois caminhos procurados, sem responder
  plano falso.

  **Atenção, próxima sessão:** o `bootstrap_state()` que se vê em `main()` **não**
  era a causa e mexer nele não corrige nada. A causa era a resolução do
  `lexicon.json` no nível do módulo, executada antes de `main()` interpretar
  `argv`, o que tornava a semeadura durante a importação uma obrigação. Por isso
  `--version` criava 23 arquivos numa árvore instalada com `data/` ao lado do
  `SKILL.md`, mesmo quando `main()` já excluía o comando do bootstrap. A
  invariante é no import: importar o motor não lê, não cria e não exige nada; a
  partir daí, só um comando que executa o motor inicializa.
- Contagem de verificações da suíte de 1.6 em `SKILL.md` estava em 48; são 68.

### Adicionado
- Modelo de execução `siie.execution_event/1` em
  `telemetry/execution_events.jsonl`, com quatro eventos
  (`skill_invoked`, `skill_completed`, `skill_failed`, `run_completed`) e schema
  extensível. `event_id` é derivado do conteúdo, então reenviar o mesmo fato não
  duplica a linha: a ingestão é idempotente.
- `outcome invoke <run_id> skill=<id> [step=…]` e
  `outcome skill <run_id> skill=<id> status=success|failure [evidence=…]`
  registram o que foi de fato chamado.

### Corrigido (atribuição)
- A confiabilidade por skill atribuía o resultado a toda skill **planejada**: um
  plano com 16 skills e duas executadas creditava as 16. Agora só skill com
  `skill_invoked` tem taxa, e `skill_failed` conta como falha daquela skill.
- Outcome sem eventos fica `unattributed`: desconhecido, nunca 0 e nunca
  sucesso. Os registros existentes não são reescritos nem reinterpretados —
  `reliability report` passa a dizer `attributed=0 unattributed=2` em vez de
  inventar taxa.
## 1.6.1 — 2026-12-07

### Corrigido
- `selftest16` abortava com `FileNotFoundError` numa instalação real, em que a
  skill contém apenas `SKILL.md` e `scripts/` e `data/`/`workflows/` vivem em
  `SIEE_HOME`: o teste de bootstrap semeava a partir da estrutura física do
  repositório. O teste agora usa uma fixture controlada e independente da
  disposição do repositório, valida a lista de arquivos semeados, a
  idempotência (nada é sobrescrito) e o caso sem fonte empacotada. Cobertura
  passou de 48 para 50 verificações, e `bootstrap_state()` não depende de
  nenhum caminho absoluto da máquina.
- A verificação de dependência ausente deixou de depender do binário estar
  instalado na máquina: passou a forçar o cenário de binário faltando.
- O programa respondia com a versão anterior. O motor trazia a versão fixa no
  próprio código e nunca lia o arquivo `VERSION`, que já estava correto: a 1.6.1
  instalada respondia `1.6.0` e gravava `1.6.0` no histórico de saúde. Agora a
  versão vem do arquivo empacotado, com a constante apenas como reserva.

### Adicionado
- O CI passou a instalar a skill como o usuário a recebe — diretório com apenas
  `SKILL.md`, `scripts/`, `data/`, `workflows/` e `VERSION`, estado e `HOME`
  isolados — e a rodar as quatro suítes ali, nas quatro combinações de sistema e
  Python, além de `npx skills add`. Antes, tudo rodava só num clone, que é o
  motivo de o defeito acima ter passado despercebido. Um fixture separado prova,
  também no CI, que um binário ausente é motivo de rejeição.

### Alterado
- Referências a documentos internos do repositório de engenharia substituídas
  por descrições funcionais; caminhos absolutos de host removidos da
  documentação distribuída.
- O CI passou a julgar o artefato, não uma cópia. Os testes rodavam neste
  repositório e nada provava que ele fosse o que o publicador gera: essa era a
  causa comum de o programa publicado responder a versão anterior e de uma tag
  apontar para um commit não verificado. Agora um job monta o pacote a partir do
  próprio checkout, compara byte a byte com a árvore testada e valida o resultado
  instalado; qualquer divergência falha citando o arquivo. Publicar uma tag sem
  execução verde do mesmo commit deixa de depender de disciplina: o commit de uma
  release é reconhecido e recusado, e a verificação de execuções verdes pode ser
  consultada antes e depois da tag (`--wait`).
  A documentação de engenharia não faz parte do pacote — a lista de arquivos
  publicados é explícita e o verificador imprime o que ficou de fora e por quê.

## 1.6.0 — 2026-12-06

### Adicionado
- Skill instalável fora deste host: `SIEE_HOME`, `SIEE_SKILLS_DIR`, detecção
  automática de raízes de agentes, fallback do léxico empacotado e bootstrap
  idempotente de `data/` e `workflows/`. `selftest16` passa com zero skills
  instaladas (S47–S48), e `SKILL.md` usa caminhos relativos com frontmatter mínimo.
- Licenciamento **Apache-2.0**: `LICENSE` canônico (11.358 bytes), `NOTICE`,
  avisos SPDX, decisão de arquitetura registrada para o licenciamento e README
  público com titularidade explicitada.
- `tools/build-public.py`: bundle em `dist/siie/` com allowlist de seeds, exigência
  de `LICENSE`/`NOTICE`, detecção de placeholders e smoke test em home vazio.
- Biblioteca global de skills: inventário provisório `inv_dc2ab3c76508e3bb`
  (13 roots, 409 instalações, 136 IDs, 140 versões, 4 grupos pendentes, 14 skills
  virtuais não resolvidas) e catálogo canônico provisório em `state/library/`
  (`index.json` + `installations.json`), separando `skill_uid`, `version_id`,
  `content_hash` e `installation_id`.
- `tools/sync.ps1` reescrito ("plan-first"): `-DryRun`, `-Report`, backup
  obrigatório com `SHA256SUMS`+`manifest.json`, `-Force` explícito, `-Pull`
  restrito a derivados e `-Check` com quatro veredictos (bitmask 1/2/4/8).
- `build --global`: registro sobre as 12 raízes do catálogo, dedupe por id com
  prioridade local, campos de proveniência (`scope`, `root`, `installations`,
  `installed_in_roots`, `identity_status`); 136 skills, benchmark de 45 casos
  inalterado (P@3 0.242); um registro obsoleto é reconstruído no escopo que já
  tinha (`global` permanece global).
- Split `global` (G01–G10) no dataset de rotulagem, para ids que só existem nas
  raízes globais; separado de fit/val/test e não entra na média histórica.
- Intenção em PT-BR: padrões de arquétipo e capacidade ganharam termos
  portugueses (revis, quebrou, relatório, grafo, tipografia…) e o plano agora
  promove primeiro o passo cuja capacidade o pedido nomeia. Medido: split global
  P@3 0.100→0.333, arquétipo 0.500→1.000, unknown 0.300→0.000; histórico de 45
  casos P@3 0.242→0.258, test 0.311→0.333. `selftest16` agora 48 testes.
- `library show|search <term>|roots` no motor: consulta somente leitura aos 136
  ids e 409 instalações do catálogo global (runtime ou checkout), sem reconstruir
  registro e sem alterar identidades.
- `tools/library-audit.py`: auditoria somente leitura do catálogo provisório contra
  o snapshot do inventário (hashes, contagens, mapeamento de instalações, regra de
  identidade, grupos pendentes), com `--selftest`; `tools/test.ps1` roda as duas.
- `tools/inventory-verify.py`: reescaneia as raízes e detecta drift no snapshot
  (exit 2 quando só a codificação legada de `content_hash` diverge), com
  `--selftest`.
- `tools/refresh-inventory.py`: re-deriva só os campos mutáveis
  (`content_hash`, `file_count`, `skill_md_sha256`, `version_id`) de um bundle
  alterado, por id explícito, com dry-run por padrão; recusa ids desconhecidos e
  versões compartilhadas com instalações não nomeadas. Emenda registrada no
  próprio snapshot (`amended`), sem tocar em identidades, raízes ou grupos
  pendentes. Aplicado à skill `siie` (154/409 hashes passam a reproduzir).
- Documentação técnica da biblioteca global (schema, modelo de identidade,
  grupos pendentes,
  proveniência medida (154/409 hashes reproduzem) e limitações.
- `tools/test-sync.ps1` (34 testes em diretórios temporários) e
  `tools/verify-audit-chain.py` (hash-chain da auditoria, aceitando prefixo legado).
- Catálogo de skills ampliado de 91 para 120 (29 novas, instaladas de fato em
  `~/.agents/skills/<nome>` via `npx skills add`): documentação e comunicação
  (`doc-coauthoring`, `internal-comms`), artefatos visuais (`brand-guidelines`,
  `canvas-design`, `theme-factory`, `web-artifacts-builder`, `slack-gif-creator`),
  frontend (`frontend-design-review`, `webapp-testing`, `vercel-composition-patterns`,
  `vercel-react-native-skills`), deploy/cloud (`deploy-to-vercel`, `netlify-deploy`,
  `render-deploy`, `cloud-solution-architect`), processo (`handoff`, `triage`,
  `retro`, `prototype`, `codebase-design`, `writing-for-agents`, `jupyter-notebook`,
  `github-issue-creator`), integrações (`linear`, `notion-knowledge-capture`),
  segurança (`security-best-practices`, `security-threat-model`) e mídia
  (`transcribe`, `speech`).

### Alterado
- Consultas (`health`, `routing report`, `reliability report`, `outcome list`,
  `verify`, `build --dry-run`) não escrevem mais no runtime: `load_registry`
  reconstrói em memória quando o cache está velho e só `siie build` persiste.
- Outcomes ganharam `population` (default `unclassified`) e `inventory_id`;
  `outcome classify` registra a mudança como revisão auditável.
- `rf37364837a` classificado como `meta_validation` (revisão 4), preservando ID,
  conteúdo, histórico e avaliações; a taxa produtiva passa a n=0.
- `parse_frontmatter` dobra escalar simples multi-linha (65 SKILL.md nas raízes
  globais ganham texto de descrição antes perdido), preserva blocos literais com
  quebra de linha e continua ignorando mapas aninhados e listas.
- `vercel-composition-patterns` e `vercel-react-native-skills`: descrição
  multi-linha (escalar simples YAML) normalizada para uma linha; sem isso o
  `parse_frontmatter` as lia como vazias e `verify` falhava em
  `all_have_description`.

### Corrigido
- Compatibilidade Python 3.9: `Path.write_text(..., newline=...)` (3.10+) foi
  trocado por `write_bytes` com UTF-8 nos fixtures de `selftest16`, que falhava
  com `TypeError` no 3.9. Validado no bundle com 3.9.13 e 3.12.10.
- Instalação limpa: `selftest` e `selftest15` agora emitem `SKIP` (exit 0) para
  asserções que dependem de catálogo com ≥85 skills ou de telemetria de lab
  inexistente, em vez de falhar numa máquina sem skills instaladas.
- Máquina sem nenhuma raiz de skills: `build_registry` e a detecção de fixture
  do `selftest16` chamavam `iterdir()` numa raiz inexistente e abortavam com
  `FileNotFoundError` (`inventory_id` já tratava `OSError`). Ausência de raiz
  agora significa zero skills (registro vazio), não erro; detectado pelo CI de
  GitHub Actions em runner limpo (Ubuntu/Windows × Python 3.9/3.12) e
  reproduzido localmente em home vazio.
- Auditoria técnica de 2026-12-06: `inventory_id` agora cobre as
  raízes globais do registro (antes só a raiz local, o que permitia declarar
  comparáveis dois catálogos diferentes); `write_json`/`_save_json` gravam de
  forma atômica; `routing` rejeita opções desconhecidas com exit 2; código morto
  (`tokens`, `classify`, `_INVENTORY_CACHE`) removido; contagens e pendências
  desatualizadas em README/AGENTS/SKILL/docs corrigidas. `tools/test.ps1` passa
  a rodar `refresh-inventory --selftest` e o `inventory-verify` real, falhando
  em drift. `selftest16` fecha em 48 testes (S46–S48).

### Limitações
- `docx`, `xlsx`, `frontend-design` e `media-use` seguem `pending_resolution`
  (linhagens/bundles distintos); `media-use` tem o mesmo `SKILL.md` e bundles
  diferentes. Nenhum grupo foi fundido automaticamente.
- Sync real executado com autorização em 2026-12-06, com backup e `-Check` = 0;
  sem publicação externa nesta data (o repositório de engenharia não tem remote;
  a publicação passou a ser feita pelo bundle gerado por `tools/build-public.py`).

### Adicionado
- Outcome tracking (`outcome start|finish|set|fail|show`, `outcomes`) com correlation_id,
  plano, rejeições, justificativas, revissões imutáveis e estados de conclusão.
- Avaliação de qualidade contextual por arquétipo (`quality rate|show|report`),
  com fonte teste/auto/humano, confiança, limitações e `not_evaluable` sem evidência.
- Feedback humano (`feedback`) sanitizado, com detecção de contradição e export.
- Métricas formais de roteamento (`routing report`): P@k, R@k, MRR, arquétipo,
  unknown, false_unknown, unnecessary_provider, fallback e routing_regret;
  divisões fit/val/test disjuntas.
- Confiabilidade por skill/arquétipo/capacidade/tipo de falha (`reliability report`),
  com taxonomia e sinalização de amostra pequena.
- Aprendizado baseado em evidência (`learning propose|list|approve|reject`),
  com proposta contendo evidência, impacto, riscos, validação e rollback.
- Replay dry-run (`replay`) com comparação de arquétipo, plan_hash e fingerprints.
- `health` agregando verify, breakers, contradições e avisos de amostra.
- `selftest16` com 18 verificações; documentação de outcomes, métricas,
  qualidade, confiabilidade, replay e health, com a decisão de arquitetura
  correspondente; baseline 1.6.0.

### Alterado
- Parser de `outcome finish` aceita `duration` e `duration_s`.
- Confiança de avaliação reduz 15% quando limitações são declaradas.
- `registry.json`/`graph.json` são determinísticos: `verified_at` é preservado
  quando o `sha256` da skill não muda, `generated_at` é reutilizado quando o
  conteúdo é idêntico e as arestas do grafo são ordenadas.
- `selftest16` isola `health.json`, `audit.jsonl` e outcomes em diretório
  temporário; rodar as suítes não altera o estado real.
- `tools/sync.ps1 -Pull` restrito a artefatos gerados (graph, registry, state,
  telemetry) e `tools/test.ps1` para rodar tudo em um comando.

### Limitações
- 1 outcome real; taxas não conclusivas (LOW-SAMPLE).
- Replay não executa skills nem efeitos externos, por desenho.


## 1.5.0 — 2026-12-06

### Adicionado
- Resolver semântico local (normalização PT, dicionário editável, equivalência de
  capacidades, desambiguação com guarda): provider_hit 0,156 -> 0,667; arquétipo
  0,222 -> 0,689; desconhecido 0,711 -> 0,067 no mesmo avaliador (n=45).
- `calib`: perfis A/B/C/D com split treino/teste, MRR e Brier; pesos nunca auto-promovidos.
- `bench`: registro contextual de benchmarks com evidência e limitações obrigatórias.
- `resilience`: mapa primário/secundário/fallback (41 capacidades), circuit breaker
  (3 falhas/900 s) e log de falhas.
- `lab`: 10 cenários de injeção de falha em subprocessos reais; 10/10 detectados,
  idempotência e integridade verificadas.
- `wfpropose`/`wfvlist`/`wfrollback`: versões de workflow com proposta e rollback.
- `expand`: candidatos externos com status (nada é instalado automaticamente).
- `trace`, `auditv` (cadeia SHA-256), `mem propose` (lições exigem 2+ execuções).
- Documentação de calibração, benchmarks, semântica, resiliência, laboratório
  de falhas, workflows adaptativos, observabilidade e plano 2.0; decisões de
  arquitetura de semântica/calibração e de resiliência/lab/auditoria; relatório
  consolidado da 1.5.

### Corrigido
- Regra de duplicidade de workflow removia fases distintas; passou a exigir
  capacidades e skills idênticas (12 workflows, 0 duplicatas reais).
- Pesos documentados no SKILL.md estavam desatualizados face ao código.

### Limitações
- Calibração usa rótulos de especialista; há 4 execuções reais, nenhuma série de desfechos.
- Rollback restaura conteúdo, não bytes (JSON reserializado).

## 1.0.1 — 2026-12-06

### Corrigido
- `plan`/orchestrate` varriam o PATH centenas de vezes (`shutil.which` por skill × step):
  plan 2,51 s -> 0,61 s; selftest 21,4 s -> 1,6 s (memoização + cache de registro por mtime).
- Skills de infraestrutura (ex.: `diagnose-ci-failures`) nunca apareciam em planos de correção:
  `infra` adicionado ao escopo do arquétipo `fix_bug`; agora aparecem e são rejeitadas com motivo
  explícito quando falta o binário.

### Adicionado
- 10 testes novos (24 -> 34): orquestração, evolução, grafo, lacunas e portão de dependência.
- Documentação de desempenho e de plano de evolução; README na raiz do pacote.

### Verificado
- Ciclo instalar/remover skill descartável: registry 91 -> 92 -> 91, `verify` ok nos dois estados.

## 1.0.0 — 2026-12-06

Primeira versão completa, construída sobre o catálogo já existente (91 diretórios de skill).

### Adicionado
- Registry gerado de `SKILL.md` + `curation.json`, com fingerprint determinístico.
- Classificador de 12 arquétipos com peso posicional.
- Scoring de 8 componentes com portões e rejeições justificadas.
- Orquestração em ondas/lanes com política de retry por classe de risco A/B/C.
- Workflow composer com 12 templates versionados e validação de schema.
- Grafo de conhecimento (skill, capacidade, ferramenta, workflow) e detecção de lacuna/provedor único/redundância.
- Telemetria `runs.jsonl`, relatório de performance e declaração explícita de métricas indisponíveis.
- Sanitização de prompt injection, classes de risco, `audit.jsonl`, `verify` com exit code.
- 24 testes de comportamento (`selftest`).

### Não feito de propósito
- Nenhuma skill de terceiro instalada nesta fase (o plano de evolução registra
  o porquê).
- Sem embeddings/LLM no roteamento: manteria o motor opaco e dependente de rede.
