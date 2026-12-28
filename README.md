# Timbre Studio AI • v0.3.0
Protótipo independente para Windows, priorizando Roland FA-06/07/08. 27/12/2026.
 
## Instalação no Windows (x64)

- Abra [Releases](https://github.com/artstampoficial-sertao/TimbreStudioAI/releases) e procure a prévia mais recente. Se ainda não estiver disponível, confira [Actions](https://github.com/artstampoficial-sertao/TimbreStudioAI/actions/workflows/windows-release.yml).
- **Setup**: baixe `TimbreStudioAI-Setup-v0.3.0-win64.exe`; o instalador em português cria um atalho no menu Iniciar e permite desinstalar pelo Windows. Não requer Python nem privilégio de administrador.
- **Portátil**: baixe `TimbreStudioAI-Portable-v0.3.0-win64.zip`, extraia a pasta completa e abra `TimbreStudioAI.exe`. Mantenha a pasta `_internal` junto ao executável.
- Confira a integridade com `Get-FileHash -Algorithm SHA256 caminho-do-arquivo` e compare com `SHA256SUMS.txt`. É um protótipo sem assinatura digital; o Windows pode mostrar aviso de reputação. Não desative suas proteções.
- O driver USB MIDI/áudio Roland não acompanha o instalador. Instale-o por fontes oficiais, de acordo com seu Windows, para a leitura física.
- O workflow testa catálogo, Tk, backend MIDI WinMM, diagnóstico simulado, instalação e desinstalação. Não valida comunicação com um FA físico. A V0.3 mantém diagnóstico somente leitura, mais notas MIDI de teste sob confirmação explícita; sem escrita de timbre.
- Sem arquivo publicado ainda? No GitHub, abra Actions → Windows - instalador e portátil → Run workflow (main). Aguarde e confira os resultados antes de baixar; as versões anteriores publicadas são preservadas.

## Novidades da V0.3

- Tela inicial **Criar timbre**: três modos — descrição, nome de referência e áudio/vídeo local. Acompanhamento em português: o que está bom, limitações e próximo passo. Correspondências vagas não são tratadas como identificação precisa. O catálogo permanece experimental.
- Diagnóstico técnico do trecho: duração, taxa de amostragem, nível, possível saturação, silêncio inicial e instruções para corrigir a gravação. Não separa instrumentos, não reconhece o modelo de piano nem mede fidelidade. Em caso de referência tecnicamente problemática, não recomenda uma receita a partir dessa referência. A busca por nome/descrição utiliza regras locais; **nenhuma IA online ou pesquisa web automática** nesta versão.
- WAV PCM 16 bits ou vídeo próprio/autorizado local (MP4, MOV, MKV, AVI, WEBM, M4V). Selecione o início em segundos. Para vídeo, instale [FFmpeg](https://ffmpeg.org/download.html) separadamente e coloque o executável no PATH. A aplicação extrai até 12 s do primeiro áudio em PCM estéreo; não baixa vídeos nem envia arquivos. Sem FFmpeg, o app indica como converter para WAV. O FFmpeg não acompanha o pacote Windows.
- O prompt para IA externa incorpora, quando disponível, o relatório e as métricas locais; o JSON pode trazer orientações opcionais em `guidance.strengths`, `guidance.limitations` e `guidance.next_steps` (listas de textos). O retorno é exibido como opinião externa, sem transformar alegações em medições.
- **Teste sonoro:** três cadências conceituais (I–V–vi–IV, I–IV–V–I e ii–V–I–I), nas 12 tonalidades maiores; controles de andamento, intensidade e canais MIDI. Exporta um MIDI sem áudio, ou envia somente notas MIDI após escolher a saída e confirmar. O botão Parar libera as notas enviadas; não envia Program Change, Bank Select, DT1 ou comandos de gravação. 
- Para comparar antes/depois: selecione uma configuração no teclado, reduza o volume, escolha a porta musical e os canais das partes desejadas, reproduza. Aplique manualmente a receita no FA e repita sem mudar os controles. Ouça pelo teclado/placa de áudio/monitoramento USB; a aplicação não sintetiza nem captura automaticamente o timbre do FA. Importe gravações WAV de antes/depois na aba Comparar áudio e ouça os arquivos pelo próprio programa no Windows. Com saída para sintetizador virtual, o áudio é desse sintetizador.
- Os testes automatizados verificam regras de orientação, WAV sintético, extração de vídeo se FFmpeg estiver disponível, cadências, exportação MIDI e liberação das notas. Nenhum instrumento físico foi usado nos testes.

## Novidades da V0.2
- Identificação Universal via MIDI: fabricante Roland, família FA e modelo FA-06/07/08.
- Diagnóstico das 16 partes do Studio Set temporário, zonas, EQ, Common e MFX SN-A; snapshots exportáveis. Somente blocos solicitados; não é backup completo. Falha de um bloco Part interrompe a leitura, falhas opcionais são listadas.
- Leitura offline dos campos tipados de um Studio Set JSON do FA Editor. Não gera arquivos para importar no FA Editor e não altera o JSON original.
- Comparação diferencial da receita com o snapshot; avisa quando a base não corresponde ou há outras zonas ativas.
- Para leitura sem interface: `python diagnostico.py --simulate --part 1`, `python diagnostico.py --ports`; escolha portas reais em `--input "..." --output "..." --part 1`. Sem --part, lê as 16. Use `--save caminho_novo.json` para exportar. O arquivo já existente não é sobrescrito.
- 17 testes de unidade aprovados, incluindo transporte sintético, validação de identidade e fragmentos. Sem teste físico. (Este é o registro da V0.2, anterior ao instalador.)
- O código original dos dois projetos externos foi estudado, mas não copiado. O adaptador JSON é independente.
 
## Começar pelo código-fonte (alternativa ao instalador)
1. Instale Python 3.10+ para Windows (inclua Tcl/Tk, padrão do instalador).
2. Extraia todo o ZIP. Abra `Iniciar.bat` (ou `py -3 app.py`).
3. Sem teclado: escolha uma das 32 receitas, altere parâmetros, camadas e exporte JSON. O botão Ver plano mostra a configuração manual. Não gera áudio.
4. Para sugestões de IA de verdade: copie o prompt, cole em sua IA de preferência, copie o JSON retornado (sem cercas Markdown) e use Importar JSON da IA. A validação bloqueia bases, parâmetros e valores fora da lista. O botão Sugerir é apenas um algoritmo local por palavras-chave.
5. Para ler o teclado: faça backup pelo painel do FA em SD antes de experimentar qualquer método de edição; instale o driver Roland oficial para o seu Windows, configure USB Driver em VENDOR (MIDI+Audio), reinicie conforme manual e ligue por USB. Rode `Instalar_MIDI.bat`. Feche o DAW/editor se ele estiver ocupando a porta. Na aba MIDI, liste as portas, escolha entrada e saída corretas (não DAW CTRL), peça a leitura da Part 1; o dispositivo e seu ID são agora identificados pelo Universal Identity Reply. Receive Exclusive deve estar habilitado. Caso falhe, não tente escrita.
6. Para Tone Match: use WAV PCM 16-bit de gravações próprias/autorizadas de notas isoladas; compare mesma altura, duração, força, pedal, ganho e sample rate, idealmente sem efeitos. O app analisa no máximo 12 segundos, sem upload. RMS e pico medem amplitude, ataque é estimativa temporal, brilho é aproximação por diferenças entre amostras, não distribuição harmônica. Não há reconhecimento musical ou otimização automática.

## Estado
- 32 receitas iniciais (15 acústicas, 10 elétricas, 7 worship); referência nominal e descrição, bases internas FA, parâmetros de Part e combinações de até 3 partes.
- Simulador e exportação JSON. Os dados são receitas originais experimentais, não timbres oficiais nem samples.
- Leitura SysEx RQ1 implementada para Part, Zone, EQ e blocos Common/MFX SN-A temporários, validando endereço, tamanho, checksum e family/model. O diagnóstico não transmite DT1, Bank Select, Program Change, notes ou solicitações de gravação.
- Ajustes na interface não modificam o instrumento. O Teste sonoro envia apenas notas, se confirmado pelo usuário. Para aplicar hoje, use o painel físico ou um editor confiável e compare manualmente. Os offsets do Studio Set podem não afetar certas bases acústicas. Use volume baixo.
- O plano numera as partes a partir de 1; no FA, em modo multi, habilite KBD switch apenas nas partes que deseja tocar, ajuste níveis relativos, verifique polifonia, efeitos globais e pedal; salve manualmente somente em slot USER livre após backup e aprovação.
- Não implementado: integração automática com modelo de IA, escuta/controle em loop, integração FA Editor, leitura profunda de SN-S/PCM e mapeamento semântico completo de efeitos, gravação temporária via SysEx, backup completo e restauração.
- O workflow Windows executa teste da interface e do instalador; consulte o resultado da execução. Driver e hardware físico não testados.
- Nenhum arquivo de fábrica ou gravação protegida acompanha o projeto. Não copie amostras Nord/Yamaha/Roland.
 
## Testar
`python -m unittest discover -s tests -v`
 
## Referências técnicas
- [Timbre de Ouvido](https://github.com/jrzsa/timbre-de-ouvido) — README e guias consultados, Apache 2.0, commit d294d4d1e3feafdd585a0ec5ae66199b3f41ae0d. Inspirou as etapas leitura, audição, confirmação, restauração; nenhum código copiado.
- [FA Editor](https://github.com/teho1/faeditor) — MIT, commit 8804e6049079d9491809da9defcd997e5de114fa. Código do editor ainda não incorporado. Ver docs/EDitores_e_integracao.md.
- [Roland FA MIDI Implementation](https://static.roland.com/assets/media/pdf/FA-06_07_08_MIDI_Imple_eng01_W.pdf) (2017), referência de RQ1/DT1, endereço e tamanho de Studio Set Part. O exemplo oficial e a tabela de mensagens usam modelo 00 00 77; texto corrido na p. 6 contém inconsistência.
- [Roland FA Sound List](https://cdn.roland.com/assets/media/pdf/FA-06_08_SoundList_je01_W.pdf) (2014), referências de nomes e bancos.
- [Roland Parameter Guide](https://cdn.roland.com/assets/media/pdf/FA-06_08_Parameter_e01_W.pdf).
- [Roland suporte conexão](https://support.roland.com/hc/en-us/articles/115005257386-FA-06-FA-07-FA-08-Connecting-to-a-Computer).
- Catálogo: veja docs/Referencias_pianos_worship.md.

- Estudo ampliado: docs/Arquitetura_V02.md (bases técnicas, Axial, prioridades e protocolo de bancada).
