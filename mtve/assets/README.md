# Contrato audiovisual MTVÊ

Identidade: grafite/preto, magenta neon, azul e ciano; halftone e recortes oblíquos, mesma linguagem das sprites aprovadas. Ficha clássica Liberation Sans, discreta. Não copiar marca MTV nem introduzir marca não aprovada.

| Slot | Entrega | Uso |
|---|---|---|
| station/bumper | 3840x2160, MP4 H.264/AAC, 2/5/10s | abertura e intervalo |
| programs/{id}/opening | 3840x2160, MP4, 5-8s | início de bloco |
| programs/{id}/title | PNG RGBA 3840x2160 | identificação de programa |
| overlays/up-next | PNG RGBA sem texto, 1920/3840 canvas | chamada dinâmica |
| overlays/weather | PNG RGBA sem texto | clima/relógio |
| overlays/countdown | PNG RGBA sem texto | posição dinâmica |
| epg/background | PNG 3840x2160 | guia de programação |
| channels/{id}/logo | PNG RGBA, 512x512 | canais |
| audio/voice | WAV PCM 48 kHz | locução ElevenLabs com voz autorizada |
| audio/music | WAV PCM 48 kHz | trilhas originais/uso licenciado |
| audio/sfx | WAV PCM 48 kHz | stingers, transições, efeitos |

Canvas lógico NUI 1920x1080, margem de segurança 5%, textos dinâmicos na TV; não rasterizar texto variável. Exportar PNG com transparência real; sprites separadas por finalidade, não colagem. Medir legibilidade na Samsung. Vídeo não pode revelar HDMI durante troca; prioridade: transição > vinheta > ficha > chamada > clima. Apenas uma inserção por vez (marca de canto independente). Não alterar som global; medir LUFS/true peak antes de mixar. Nenhum slot reservado equivale a arquivo pronto. Arquivos futuros: ID estável, caminho, dimensão, duração, SHA-256, origem/licença, aprovação e versão; nada de credenciais.

Locu��o: grafia visual MTV�, pron�ncia EMETEV� (Emetev� nos textos de TTS). Portugu�s brasileiro, sem soletrar. Validar por escuta, n�o apenas pelo texto. M�sica instrumental original sem imitar temas conhecidos.
