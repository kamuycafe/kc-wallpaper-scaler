# Bibliotecas compartilhadas LGPLv3 — 6.12.1

O programa utiliza Qt, PySide6 e Shiboken6. Leia LGPL-3.0.txt e GPL-3.0.txt. É permitida a modificação das bibliotecas e a engenharia reversa para depurar essas modificações. O aplicativo não exige assinatura privada das alterações nem valida hashes de Qt na inicialização. A verificação dos pacotes de IA é independente.

## Fontes e entrega

FONTES-QT.json relaciona os cinco tarballs por URL oficial, bytes e SHA-256. O conjunto preparado em paralelo ao ZIP chama-se Fontes-LGPL. Contém qtbase (Core, Gui, Widgets, Windows), qtsvg (incluindo plugins), qttranslations (catálogos), qttools (lrelease) e pyside-setup (ambos os bindings). DOSSIE-QT.json registra scripts e atribuições. WHEELS-QT.json identifica os wheels. Os arquivos oficiais foram preservados intactos. O pacote mantém avisos e licenças, os fontes Python da aplicação e TS editáveis.

Para distribuição por download, disponibilizar o conjunto correspondente gratuitamente no mesmo local e nas mesmas condições de acesso que os binários, com indicação visível junto ao ZIP. Manter acesso pelo período devido. Incluir opções, scripts e patches correspondentes às bibliotecas entregues, inclusive alterações do fornecedor. As fontes upstream estão disponíveis localmente. Não há oferta pública ativa. Ainda faltam evidências de equivalência exata aos wheels. Nenhum endereço futuro foi apresentado como link ativo.

## Substituição e retorno

1. Feche o aplicativo. Duplique a pasta portátil em local gravável. Preserve data em backup e trabalhe na cópia.
2. Em runtime/Lib/site-packages substitua PySide6 e shiboken6 por um conjunto compatível com Windows x64 e Python 3.14. Mantenha Qt6Core, Qt6Gui, Qt6Widgets, Qt6Svg, pyside6.abi3 e shiboken6.abi3 coerentes com os módulos .pyd. Use plugins/platforms, plugins/imageformats e plugins/iconengines sob PySide6. Mantenha translations. Não misture plugins de versões incompatíveis.
3. Confira na raiz com runtime\python.exe -B -c "import PySide6,shiboken6;from PySide6.QtCore import qVersion;print(PySide6.__file__,shiboken6.__file__,qVersion())". Inicie por Iniciar.cmd. Verifique SVG, importação, recorte, idioma e exportação. Para desfazer, feche o programa e restaure o conjunto original inteiro.
4. Teste OS016 em cópia independente confirmou a carga de PySide6 6.12.1 com marcador de teste no módulo Python e operação da interface e exportação. Não houve recompilação das DLLs C++ nem teste de ABI de uma DLL modificada.

## Reconstrução de referência

Use MSVC x64, Windows SDK, CMake, Ninja, Python 3.14 e LLVM/Clang compatíveis em prefixo separado. Rode configure.bat de QtBase com -shared -release -prefix e o caminho escolhido. Compile com cmake --build e instale com cmake --install. Configure QtSvg e QtTools com qt-configure-module do prefixo, resolvendo antes os requisitos indicados nos respectivos CMakeLists. Gere os QM dos TS de qttranslations com lrelease. Para os bindings, siga setup.py, build_scripts e receitas Coin de pyside-setup com qtpaths do prefixo. Registre versões, parâmetros e patches. Compare o conjunto de módulos, ABI e avisos antes da troca. Esta receita não garante reprodução binária idêntica.
