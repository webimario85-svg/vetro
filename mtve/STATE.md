# MTVÊ — checkpoint único

## Objetivo e regras
Emissora musical local para Samsung Tizen, baseada no player existente. Notebook hospeda cache, programação e controle; TV reproduz e renderiza. Nenhum deploy automático, alteração do Dock, catálogo ativo ou do OmegaTube upstream por esta branch. Preservar direitos/licenças e termos dos provedores; nenhum download de clipe por este motor. Não apresentar ranking editorial como ranking histórico.

## Macroblocos e gates
| Marco | Escopo | Gate |
|---|---|---|
| M1 / 1.7 | grade por hora, motor de rotação, gêneros, décadas, região, separação de artista e faixa; histórico persistente, API de programação em modo sombra, integração TV com fallback | testes determinísticos, catálogo autorizado, logs de decisões, offline/falha de rede, reprodução real |
| M2 / 1.8 | máquina de estados de inserções (ficha, vinheta, clima, chamadas), pacote de identidade, variantes por bloco e horários, Top 10 apenas com fonte validada | sem sobreposições, clips não interrompidos, áudio sem picos, captura real |
| M3 / 1.9 | painel local responsivo iPhone, no ar, fila, favoritos, histórico, pedidos por QR, autenticação LAN e rate limit | sem exposição pública, ações idempotentes, testes de permissões e dispositivo |
| M4 / 2.0 | Brasil, Rock, 80s, 90s, 2000s, Acústicos; grade por canal, EPG agora/próximo e navegação remota | troca estável, catálogo suficiente, programação coerente |
| M5 / 2.1 | volume consistente (sem alterar global da TV), CRT/VHS opcional, telemetria local e recuperação | comparação A/B, latência, uso memória, soak test e rollback |

## Estado atual — 30/11/2026
- Base TV instalada: MTVÊ 1.6.16; clima conectado ao cache, teste visual anterior inconclusivo (HTTP 503 e janela perdida). Não marcar visual PASS.
- Vetro fork: branch feature/mtve-broadcast, worktree isolado. Não tocar na branch feature/music-home-native nem em OmegaTube local/vetro-music-native (upstream AGENTS pede não commitar).
- M1a: engine/scheduler.py e CLI preview.py, oito blocos cobrindo 24h, allowlist explícita, fallback registrado. Lista de 15 seeds legadas usada apenas na prévia local; não comprova direitos ou disponibilidade. 7.884 candidatos (official=null) não são admitidos automaticamente. Rank status editorial, sem alegação de posição histórica.
- M1b parcial: engine/shadow.py implementa SQLite, eventos idempotentes e API /program, /plays e /health restrita a loopback; testes HTTP reais locais. Não conectado à TV, não recebe reprodução real. Próximo: integração assíncrona com fallback na TV e validação sem alterar fila ativa.
- M2: contrato de mídia em assets/README.md e manifest.json; espaços reservados, sem arte/áudio novos nesta etapa. Produção de imagens originais no ChatGPT; narração/música/SFX originais ou licenciados no ElevenLabs; verificar plano/licenças e consentimento de voz. Aprovação visual/auditiva antes de incorporar.
- Sem chave, token, endereço privado, banco, pacote assinado, clipes ou credenciais neste Git.

## Referências de benchmark (não dependências)
Tunarr (https://github.com/chrisbenincasa/tunarr), ErsatzTV (https://github.com/ErsatzTV/legacy), AzuraCast (https://github.com/AzuraCast/AzuraCast), Retro-TV (https://github.com/tsali/retro-tv), Spincycle (https://github.com/davisc01/spincycle), OmegaTube (https://github.com/IIyn/omegatube), libretro shaders (https://github.com/libretro/slang-shaders). Avaliar licença/compatibilidade antes de reaproveitar código.

## QA comprovado
19 testes PASS (motor e HTTP/SQLite), manifesto JSON válido, prévia real local de 10 clipes com 6 BR e 4 fallback fora do bloco por insuficiência de seeds. Sem deploy ou mudança de fila. A integração em produção e o visual do widget seguem pendentes.

## M1b - observacao real
24 testes PASS. capture-observations.ps1 + observer.py leram log real da Samsung sem mudar o player: 12 primeiros frames confirmados, 12 IDs encontrados no catalogo, nenhum nas 15 seeds; segunda importacao inseriu zero duplicados. Oito tentativas LOGIN_REQUIRED; nao tentar contornar o bloqueio do provedor. Horarios estimados pelo mtime e offset; nenhum candidato promovido. SQLite local e relatorio fora do Git. A fila sombra sugeriu 10 clipes (6 BR, 4 fallback), nao enviada ao player. Proximo: validar acesso autorizado aos clipes e aprovar catalogo suficiente; depois integrar cliente de fila assincrono com fallback. Captura e importacao sob demanda, nao servico continuo.

## M1c - admission gate
36 testes PASS. engine/admission.py valida aprovacao explicita, evidencias de direitos, integridade SHA256 e caminho seguro de arquivos locais, saude do provedor e validade de verificacao de embeds. Preflight real: 12 candidatos observados separados para revisao local, zero aprovados, minimo 10 para liberar piloto. Nenhum download, promocao ou troca de fila. LOGIN_REQUIRED persiste no ultimo log; login oficial e embed permitido sao distintos de autorizacao para reproduzir via cliente nativo. Referencias: https://support.google.com/youtube/answer/3015415 e https://developers.google.com/youtube/terms/required-minimum-functionality . A API shadow permanece separada; gate ainda nao ligado ao player. Proximo: M1d adaptador de midia local propria/licenciada e QA com fixture sintetica, seguido de aprovacao de fontes e integracao assincrona; nunca tratar fixture como clipe real.

## M1d / M2a - independent of provider
TV 1.6.17 installed (exit 0, package version confirmed, Dock active); account screen reachable via OK, Google device code issued but display truncated. Authentication remains optional and unresolved; playback pauses on login/rate limits. Local OmegaTube changes not committed per upstream AGENTS. Backup mtve-before-1.6.17; build script mtve-account-1617.ps1. No device code or credentials committed.
Local-only rundown validates explicit approvals, SHA256, safe paths and H264/AAC yuv420p profiles with ffprobe. QA fixture generated locally with FFmpeg, 4 seconds, 1280x720, accepted with timestamps; not a broadcast clip. No network/provider call. Overlay arbiter handles credits/up-next/weather/countdown, transition and bumper priority, safe end guard. 43 tests PASS. Both components remain prototype/shadow; no integration or deployment of them on TV. Next: M2b asset production and native preview/test harness; local playback adapter QA and rights-approved media pool before live queue.

## M2b - Opera asset batches
Three separate Opera ChatGPT chats submitted for nine original visual assets: overlay sprites, program/bumper frames, EPG and interval. First generated image observed in browser; remaining outputs not verified or imported. Batch chat references in assets/generation-batches.json; intake dirs mtve-media/incoming/lote-a,b,c outside Git. User requests generative AI in separate Opera tabs, not in orchestration chat. Next: download each output, visual/alpha/dimension/hash QA, approve individual assets, then animate and pair with ElevenLabs original audio; no runtime changes or deployment.

## M2c - HyperFrames motion pipeline
HyperFrames 0.10.2 + GSAP 3.13.0 installed isolated on E:\mtve-motion-runtime, dependencies pinned; source and reproducible render script in mtve/motion. Automatic Chrome headless shell failed; installed Chrome via HYPERFRAMES_BROWSER_PATH works. Lint 0 errors/0 warnings; first 5s render decoded and reviewed, contrast and texture corrected. Revised 1080p30 render in 36.3s, H264/yuv420p 150 frames, FFmpeg decode PASS, center frame visually checked. Local artifact E:\mtve-motion-runtime\renders\mtve-ident-v2.mp4 SHA256 C86B6946ABC9FAB135BC8B54D82AA51928331C7571357F28FD59D9E7B0805FC5. Uses existing logo and procedural geometry; silent prototype, not deployed. Nine Opera gallery assets confirmed available, bulk download requested but transfer not verified. Next: import and validate gallery assets, ElevenLabs original audio, 4K60 benchmark and real TV QA. Do not claim master approved.

## M2d - master 4K and sonic identity
HyperFrames render 3840x2160 60fps H264/yuv420p, 300 frames, 5s, elapsed 163.9s, exit 0; FFmpeg decode exit 0 and center frame checked. E:\mtve-motion-runtime\renders\mtve-ident-4k60.mp4 SHA256 0B07ED60524F83478BE96F455DC5CFBD72965FBB1CF085555B35250BD559B4D0. ElevenLabs via Opera: original instrumental MTVÊ Flash (5s) confirmed in generations history; narration text Emetevê! A música não para., generated UI audio available. WAV/music and speech download initiated; files not verified on notebook. Account reported 5% credits remaining; no upgrade or additional generation. Next: retrieve audio and nine visual assets, listen/verify pronunciation and licensing, sync music+voice, measure peak and loudness, QA TV. No deployment.

## M2e - media intake and mix
Opera saved files directly at D:\ root. All nine PNGs and two audio sources copied with matching SHA256 to mtve-media/incoming. Three sprites 1942x809 RGBA with alpha-zero corner; six backgrounds 1672x941 RGB. Contact sheet checked; Mix Brasil composition is dense and needs text-safe adaptation. Source resolution is below 4K. Exact intake metadata in assets/intake-manifest.json; no assets approved for deployment yet. Original music 5s stereo 48kHz, voice 2.69s mono. Music has silence from 3.39s, voice starts at 0.65s; silent tail remains candidate pending listening/SFX. FFmpeg mix-ident.ps1 creates E:\mtve-motion-runtime\renders\mtve-ident-4k60-mix-v1.mp4, H264 4K60 + AAC stereo 48kHz, 5s, decode exit 0, -16.2 LUFS, -3.0 dBFS true peak. No auditory QA/rights confirmation or TV playback yet. Next: audition pronunciation and mix, then isolated TV playback test; adapt program backgrounds into motion variants. No deployment.

## M2f - Program motion and TV transport QA
Three program previews (Flashback, Volume Maximo, Mix Brasil) rendered using original imported backgrounds, existing logo and GSAP template; all 1080p30, 5s, silent; render + ffmpeg decode exit 0 and center frames visually reviewed. Exact paths/hashes in assets/program-preview-manifest.json, files E:\mtve-motion-runtime\renders. TV fetched mixed 4K60 ident through one-shot allowlisted LAN QA server, SHA256 exact, qtdemux/h264parse/aacparse to fakesink exit 0, no changes to playback or package. This is transport/parser QA, not hardware decoder, screen or audio QA. No voice audition or additional ElevenLabs generation. Next: native playback test with explicit QA harness, verify actual pronunciation, produce program-specific voice/music, integrate overlays and runtime behind safe toggle. No deploy.

## Retomada
Ler este checkpoint, git status/worktree/log e PRs; executar testes; avançar M1b em macrobloco, sem replay de história. Manter arte e áudio em lotes separados, versionar manifesto e hashes. Não publicar resultados fictícios.
