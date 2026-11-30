# MTVÊ — pipeline de motion
HyperFrames 0.10.2 + GSAP 3.13.0, Node >=22.19, Chrome instalado e FFmpeg/FFprobe. Dependências fixadas no lockfile. Referência: https://github.com/heygen-com/hyperframes. Render local, sem API de vídeo generativo; composição HTML/GSAP determinística. O script monta a composição em E: e usa somente a marca já existente, indicada por caminho. Nenhum asset binário, token ou perfil de navegador entra no Git.

## Reproduzir no Windows
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\render.ps1 -Logo 'CAMINHO_DA_MARCA_APROVADA.png'
# Master candidato para QA (não é default até medir):
powershell -NoProfile -ExecutionPolicy Bypass -File .\render.ps1 -Logo 'CAMINHO_DA_MARCA_APROVADA.png' -Resolution 4k -Fps 60 -Quality delivery
```
O runtime usa E:\mtve-motion-runtime para evitar ocupar D:. O Chrome instalado funciona via HYPERFRAMES_BROWSER_PATH quando o download automático do headless shell falha. Telemetria desativada. Não abrir o perfil principal do Chrome; o renderer cria seu contexto isolado.

## Gates
- Lint sem erros e render concluído; inspecionar quadros em pontos-chave e vídeo integral.
- FFprobe e decode FFmpeg: H.264/yuv420p, resolução, FPS, duração; adicionar faixa AAC 48 kHz após mixagem, medir loudness e picos.
- 1080p30 é o piloto. 4K60 é objetivo sujeito a benchmark de render e teste real de decodificação na Samsung.
- Vinheta de 5s é protótipo silencioso; não é master. Grafismos procedurais e marca existente; os nove assets gerados via Opera ainda aguardam transferência/validação. Não usar uma imagem de grade como sprite.
- Produzir trilhas, stingers e locução no ElevenLabs em abas do Opera; consentimento e licença verificados. Aprovação visual/sonora antes de trocar a vinheta instalada.

## Programas
`render-programs.ps1` confere os hashes das artes no intake-manifest e produz Flashback, Volume Maximo e Mix Brasil a partir de program-template.html/programs.json. Preview 1080p30 de 5s, sem audio, com logo existente e texto dinamico. Os titulos e chamadas sao candidatos editoriais. O gate de audio e visual na TV permanece obrigatorio.
`serve-tv-qa.py` entrega apenas um MP4 de QA a um IP privado especifico, fecha apos entrega ou prazo. Teste de recepcao, SHA256, qtdemux, h264parse/aacparse para fakesink, sem renderizar tela, sem trocar app nem persistir arquivo na TV. Nao equivale a teste do decoder/alto-falante.
