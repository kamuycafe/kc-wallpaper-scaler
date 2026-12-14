# Privacidade do KC Wallpaper Scaler v2.0.2

Desenvolvido por Urso & Rina  
Com assistência de implementação do Codex  
© 2026 Kamuy Café

O KC Wallpaper Scaler processa as imagens e os carimbos no computador, com bibliotecas locais. A fila, a comparação e os resultados da sessão ficam no processo, com arquivos de trabalho temporários quando necessários. A revisão do código não identificou envio de imagens ou metadados, instrumentação analítica, cadastro de usuário ou registro de cliques em contribuições. O subprocesso de segmentação desabilita a telemetria do ONNX Runtime.

| Dados locais | Localização e finalidade |
| --- | --- |
| Preferências e perfis | **data/settings.json**, junto ao aplicativo portátil. Guarda idioma, exportação, pasta escolhida, motor, GPU, fundo e perfis de carimbo. Pode conter caminhos e nomes definidos pelo usuário. |
| Logotipos de carimbo | **data/logos/**. O aplicativo cria cópias PNG para reutilização nos perfis. |
| Diagnóstico | **data/kc-scale.log**, com rotação a 1.000.000 bytes e até duas cópias. Pode incluir nomes de arquivos, caminhos, saída do motor e erros. |
| Arquivos de trabalho | Diretório temporário do usuário para prévias, imagens intermediárias e máscaras. A limpeza é feita no encerramento normal. Uma interrupção abrupta pode deixar resíduos. O exportador usa um temporário na pasta de destino. |
| Imagens exportadas | Pasta escolhida pelo usuário. Os nomes derivados podem identificar os arquivos originais. |

O programa ajusta a orientação pela informação EXIF. A exportação reencoda a imagem e o conjunto de metadados pode variar conforme o formato e as operações. Em um teste com uma imagem sintética, o PNG direto preservou o perfil ICC, enquanto JPEG e WebP descartaram esse perfil. Nenhum dos três preservou autor EXIF nem comentário textual PNG da amostra. A exportação não é um processo de anonimização. O conteúdo visual, o nome e alguns metadados podem identificar a origem.

O gerenciador de componentes acessa GitHub, PyPI e NuGet somente para instalações solicitadas pelo usuário. Os componentes ficam em data/components. O processamento posterior é local.

O motor externo escolhido pelo usuário opera com as permissões da conta local. A sessão também pode acessar caminhos de rede escolhidos pelo usuário e o seletor do Windows pode exibir locais de rede ou sincronizados. Essas operações pertencem ao motor escolhido, ao sistema ou ao serviço de armazenamento. Revise os arquivos de diagnóstico antes de compartilhá-los.

Na primeira abertura, apenas após confirmação e sem a pasta wheels, preparar_qt.py obtém duas dependências de interface em files.pythonhosted.org. O servidor recebe os dados normais de conexão. O instalador não envia imagens. É possível usar wheels locais. Após confirmação, o iniciador pode baixar da Microsoft o Visual C++ x64 e executar o instalador oficial após verificar SHA-256 e assinatura.
