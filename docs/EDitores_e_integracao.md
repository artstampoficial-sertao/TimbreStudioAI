# Estudo de editores de hardware
## Melhor candidato: teho1/faeditor
https://github.com/teho1/faeditor — README, LICENSE e CMakeLists.txt consultados. MIT (Copyright 2026 Tehol), Qt/QML + C++20 + RtMidi 6.0.0. CMake inclui Windows/MSVC e backend WinMM. README anuncia artefato ZIP de Windows pelo workflow "Windows build": https://github.com/teho1/faeditor/actions . O artefato/binário não foi baixado nem executado; pode exigir login no GitHub. 
Componentes concretos no CMake:
- src/midi/SysexEngine.cpp, RolandChecksum.cpp, AddressMap.cpp: transporte, checksum e mapa.
- src/platform/RolandFAPlatform.cpp, AutoDetectRolandPlatform.cpp: camada de dispositivo.
- src/model/SnAcousticToneModel.cpp, SnSynthToneModel.cpp, PcmSynthToneModel.cpp, MfxModel.cpp: edição por motor.
- src/model/StudioSetModel.cpp, PartModel.cpp, TemporaryToneModel.cpp: Studio Set e timbres.
- src/project/ProjectStore.cpp e src/undo/UndoController.cpp: biblioteca local e recuperação.
O README esclarece que o FA recebe edição em memória temporária; para persistir slot USER, utilize Write no painel. Manipulação experimental de backups SD SVD/BIN não deve ser usada para o MVP.
 
Proposta: integrar/adaptar sob licença MIT (manter copyright/licença e conferir componentes Qt e terceiros), não copiar UI nem extrair recursos de terceiros. Criar módulo novo "Receitas AI" com a interface original desta versão, validar a receita e resolver semântica de parâmetros para o motor correto. Em seguida: (1) auto-identidade + leitura de 3 patches no hardware; (2) snapshot e comparação prévia; (3) permitir apenas endereços temporários aprovados e um parâmetro por vez; (4) ler de volta e desfazer; (5) testar 2/3 layers, zonas e MFX; (6) salvar no painel, nunca escrever automaticamente memória permanente; (7) captura áudio USB e otimização limitada.
 
## Outros
- FA Workstation Editor (Windows, tchelomgf, 2020): https://www.forums.rolandclan.com/viewtopic.php?t=58136 . Autor publica instalador em https://dl.orangedox.com/FAEditorInstall . Não confirmada disponibilidade atual, licença aberta nem segurança do instalador; não incorporado.
- Midi Quest (Sound Quest), comercial: https://squest.com/Products/MidiQuest13/Instruments/RolandFA-06/index.html . Editor/librarian, bancos, MFX, undo e backups. Sem intenção de reproduzir interface ou depender do software pago.
- FA-StudioSetEditor (mosynthkey): https://github.com/mosynthkey/FA-StudioSetEditor . Acesso web: https://mosynthkey.github.io/FA-StudioSetEditor/index.html . Código público (JS, mapa de parâmetros), mas não achamos LICENSE nem LICENSE.md. Não copiar sem licença/permissão.
- Timbre de Ouvido: https://github.com/jrzsa/timbre-de-ouvido . Apache 2.0; Mac/Krome 61 testado pelo autor. A adaptação Python atual é independente e só leitura; projeto original mantido intacto.
