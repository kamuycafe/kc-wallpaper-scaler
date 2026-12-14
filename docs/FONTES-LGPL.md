# Bibliotecas compartilhadas LGPLv3 — 6.12.1

O programa utiliza Qt, PySide6 e Shiboken6. Leia LGPL-3.0.txt e GPL-3.0.txt. É permitida a modificação das bibliotecas e a engenharia reversa para depurar essas modificações. O aplicativo não exige assinatura privada das alterações nem valida hashes de Qt na inicialização. A verificação dos pacotes de IA é independente.

## Fontes e entrega

FONTES-QT.json relaciona os cinco tarballs por URL oficial, bytes e SHA-256. O conjunto preparado em paralelo ao ZIP chama-se Fontes-LGPL. Contém qtbase (Core, Gui, Widgets, Windows), qtsvg (incluindo plugins), qttranslations (catálogos), qttools (lrelease) e pyside-setup (ambos os bindings). DOSSIE-QT.json registra scripts e atribuições. WHEELS-QT.json identifica os wheels. Os arquivos oficiais foram preservados intactos. O pacote mantém avisos e licenças, os fontes Python da aplicação e TS editáveis.

Esta edição não transporta binários Qt, PySide6 nem Shiboken6. O usuário pode fornecer um conjunto compatível local em runtime/Lib/site-packages/kc-qt ou usar os wheels oficiais do PyPI. O instalador copia os 58 arquivos definidos em qt.sha256 sem modificar seu conteúdo. A verificação de integridade só se aplica à instalação oferecida. Os cinco arquivos upstream 6.12.1 são referências. Não se afirma equivalência binária ou cobertura de patches não publicados. Uma distribuição futura com binários exige verificar fontes correspondentes, scripts, patches e acesso equivalente.

## Substituição e retorno

1. Feche o aplicativo. Duplique a pasta portátil em local gravável. Preserve data em backup e trabalhe na cópia.
2. Em runtime/Lib/site-packages/kc-qt substitua PySide6 e shiboken6 por um conjunto compatível com Windows x64 e Python 3.14. Mantenha Qt6Core, Qt6Gui, Qt6Widgets, Qt6Svg, pyside6.abi3 e shiboken6.abi3 coerentes com os módulos .pyd. Use plugins/platforms, plugins/imageformats e plugins/iconengines sob PySide6. Mantenha translations. Não misture plugins de versões incompatíveis.
3. Confira na raiz com runtime\python.exe -B -c "import PySide6,shiboken6;from PySide6.QtCore import qVersion;print(PySide6.__file__,shiboken6.__file__,qVersion())". Inicie por Iniciar.cmd. Verifique SVG, importação, recorte, idioma e exportação. Para desfazer, feche o programa e restaure o conjunto original inteiro.
4. Para restaurar, mova a pasta kc-qt para backup fora de site-packages e abra novamente pelo Iniciar.cmd. É possível manter uma biblioteca modificada compatível sem reinstalar. Não apague data. O programa não confere assinaturas nem hashes próprios de Qt ao iniciar.

## Reconstrução de referência

Use MSVC x64, Windows SDK, CMake, Ninja, Python 3.14 e LLVM/Clang compatíveis em prefixo separado. Rode configure.bat de QtBase com -shared -release -prefix e o caminho escolhido. Compile com cmake --build e instale com cmake --install. Configure QtSvg e QtTools com qt-configure-module do prefixo, resolvendo antes os requisitos indicados nos respectivos CMakeLists. Gere os QM dos TS de qttranslations com lrelease. Para os bindings, siga setup.py, build_scripts e receitas Coin de pyside-setup com qtpaths do prefixo. Registre versões, parâmetros e patches. Compare o conjunto de módulos, ABI e avisos antes da troca. Esta receita não garante reprodução binária idêntica.
