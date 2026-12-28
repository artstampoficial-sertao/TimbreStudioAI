# Investigação técnica e roteiro de implementação v0.2
## Objetivo
Criar um programador de timbres original para Windows e Roland FA-06/07/08, com geração assistida por texto, biblioteca de receitas, diagnóstico do hardware e futura comparação acústica. Sem reproduzir gravações, patches, UI proprietária ou arquivos de expansão.
 
## Comparação das bases
**FA Editor (teho1/faeditor)**: MIT, Qt/QML, C++20, RtMidi, WinMM no Windows. A leitura de seus arquivos confirmou:
- AddressMap.h/.cpp e SysexEngine.h/.cpp: empacotamento 7-bit, RQ1/DT1 e verificação de resposta; model 00 00 77.
- AutoDetectRolandPlatform e RolandFAPlatform: descoberta de portas, exclusão de DAW, identidade, seleção de adaptador e leitura/escrita por bloco.
- SnAcousticToneModel e SnAcousticInstCatalog: Inst + 32 Modify; campos dependem do tipo de instrumento (piano, EP, órgão, etc.). Não utilizar sem confirmar o Inst.
- StudioSetModel e PartModel: 16 Parts, bancos, nível, pan, zona, mute, chorus/reverb e overlays nos bytes originais (não zerar campos desconhecidos).
- EffectsModel e MfxModel: efeitos globais e MFX do Tone são distintos. O modelo MFX usa parâmetros dependentes do algoritmo; não tratar qualquer valor como porcentagem.
- ProjectStore: JSON da biblioteca (studioSet.parts, effects, audioFx, sysexBlobs, toneBlobs, systemBlobs). A V0.2 somente interpreta o subconjunto tipado, sem escrever/importar no editor.
- UndoController: referência de undo/redo, não é garantia de recuperação após desconexão.
  Link: https://github.com/teho1/faeditor (commit de referência 8804e6049079d9491809da9defcd997e5de114fa).
  Windows: consulte Actions https://github.com/teho1/faeditor/actions ; o README afirma que existe workflow de Windows. Binário não inspecionado/testado.
**Timbre de Ouvido** (https://github.com/jrzsa/timbre-de-ouvido): Apache 2.0, fluxo conversacional de programação para Korg Krome; leitura antes de alterações, pedido de confirmação para persistência; documentação original afirma suporte testado em Mac/Krome. Usar como referência de fluxo, não confundir protocolos de marcas.
 
## Hardware, drivers e estratégia
- FA-06/07/08: 16 partes, polifonia dependente da carga até 128 vozes, 2 slots Wave Expansion e 16 MFX. USB Vendor MIDI+Audio para receber áudio do teclado e enviar MIDI; Generic é MIDI apenas. Driver oficial: https://www.roland.com/global/products/fa-06/support/
- Identidade Universal FA: Device family 77 02, family number 00 00, byte de modelo 00=FA-06, 01=FA-08, 02=FA-07. RQ1 usa model 00 00 77. Referência: https://static.roland.com/assets/media/pdf/FA-06_07_08_MIDI_Imple_eng01_W.pdf
- Snapshot de diagnóstico não equivale a backup SD. Faça backup próprio pelo painel antes de mexer com editores, não incorpore dados de fábrica em repositório público.
- Leituras V0.2: Part (0x4C bytes), Zone (0x23), Part EQ (8), SN-A Common (71), SN-A MFX (145). Blocos SN-A só solicitados quando banco MSB indica SN-A. A aritmética de endereço é base-128, não hexadecimal linear.
- No piano acústico, Modify 1/2 controlam resonâncias (0–127), Modify 3 ruído do martelo (−2…+2), Modify 4 largura estéreo (0–63), Modify 5 nuance (1–3), Modify 6 caráter tonal (−5…+5). Confirmar no painel antes de interpretar, pois o Inst raw não deve ser confundido com o número exibido. Fonte: Roland Reference Manual p.46, Parameter Guide e SnAcousticInstCatalog.cpp.
- Aplicar alterações na memória temporária em pequenas transações: ler, comparar, confirmar, enviar somente whitelist temporária, ler de volta, interromper em erro e permitir desfazer. Não implementar persistência automática; salvar manualmente em USER livre.
 
## Descoberta importante: Axial
As expansões oficiais ampliam a paleta de ondas do FA, diferentes do sampler de pads. Não baixar nem redistribuir os arquivos; o usuário pode obtê-los do fabricante sob os termos vigentes.
- EXP-09 Complete Piano: piano brilhante/definido, amostragem de 88 notas e 4 níveis de dinâmica. https://axial.roland.com/articles/exp-09-complete-piano-collection/
- EXP-04 Concert Piano: piano europeu, 50 timbres/48 waveforms; opção clássica com gravações próximas e distantes. https://axial.roland.com/articles/exp-04-concert-piano-collection/
- EXP-05 Electric Piano: 50 timbres/168 waves, EPs e clavs, opção para worship/neo soul. https://axial.roland.com/articles/exp-05-electric-piano-collection/
- EXP-02 Keys: teclas e synths vintage, incluindo pads. https://axial.roland.com/articles/exp-02-keys-collection/
- EXP-11 Analog/Digital Vintage Synth: referência futura para pads/leads. https://axial.roland.com/category/fa-06_fa-07_fa-08/
- EXP-08 Strings: referência futura para layer. https://axial.roland.com/category/fa-06_fa-07_fa-08/
- Só há dois slots. A primeira combinação que proponho é EXP-09 + EXP-05, preservando pads internos. Alternativa EXP-04 + EXP-05 para piano mais clássico. Não instalar automaticamente: substituir expansão pode alterar o som de projetos dependentes. Confira slots atuais e backup antes. Instruções oficiais: https://support.roland.com/hc/en-us/articles/115004156863-FA-06-FA-07-FA-08-Importing-EXP-Series-Sound-Sets-Downloaded-From-The-Axial-Website
- A V0.2 não inclui programas/bancos EXP, porque depende de quais expansões estão instaladas e de suas listas verificadas. Planejar inventário dos slots e detecção.
 
## Arquitetura recomendada
1. Interface própria em PT-BR (já iniciada), biblioteca 32 receitas, comandos semânticos, camadas, comparação.
2. Motor semântico: traduzir "mais aveludado", "menos martelo", "pad mais longo" em parâmetros específicos do engine e verificar limites/compatibilidade. Não enviar MIDI bruto vindo de IA.
3. Adaptador FA: automação mediante protocolo MIDI documentado, ou futuro aproveitamento seletivo do código MIT do FA Editor, preservando licença/avisos; checagem de licença de dependências Qt/RtMidi. Sem copiar UI.
4. Diagnóstico: snapshot temporário por bloco, plano diferencial com banco/patch, confirmação e readback.
5. Tone Match: WAV PCM autorizado, mesma nota/velocity/pedal e ganhos; medir espectro por bandas (FFT/STFT), intensidade, envelope, dinâmica em múltiplas velocidades e relação estéreo. O protótipo mede apenas RMS, pico, estimativa de ataque e proxy de brilho; não infere a origem exata. Melhores comparações requerem notas isoladas, não arranjos protegidos. Otimização futura por pequenas variações e pontuação, com limites e aprovação auditiva.
6. Receita exportável que usa apenas recursos presentes no instrumento. Nunca exportar gravação de terceiros, dados de fábrica nem dumps do usuário para o GitHub.
 
## Testes de bancada pendentes
A. Conectar FA com driver oficial; escolher portas corretas, ler Part 1 de Full Grand.
B. Conferir modelo e ID de dispositivo, banco e programa no painel, nível e sends. Verificar os 32 Modify do SN-A, registrar categoria de Inst.
C. Ler 16 parts, comparar zonas, EQ, programas e MFX. A leitura não deve alterar o instrumento. Repetir em Full Grand, '73 Pure e pad. Enviar apenas resultado necessário, sem postar dumps publicamente.
D. Só após esses testes: alteração temporária simples, nível de Part em passos pequenos, volume de monitor baixo, re-leitura e A/B de uma nota; depois teste de restauração. Habilitar escrita em nova versão explicitamente experimental.
E. Avaliar controle de expressão por camada, reverb global e MFX; salvar manualmente no teclado.
F. Comparar áudio gravado em USB, revisar os timbres e registrar evidências.
 
## Repositório proposto: artstampoficial-sertao/TimbreStudioAI
Criar repositório novo sem copiar código dos projetos de terceiros. Iniciar com esta V0.2, código, docs e testes; CI Windows e Linux. Não publicar snapshots, dumps, WAVs, chaves, backups SD ou expansões. Não sobrescrever arquivos existentes e não atribuir licença a código de terceiros sem manter seus termos.
