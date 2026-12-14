# KC Wallpaper Scaler 2.0.1 — Créditos e avisos

Desenvolvido por Urso & Rina · Kamuy Café · © 2026 Kamuy Café. Assistência de implementação do Codex. O texto MIT em LICENSE cobre o código próprio. Preserve copyright, permissão e isenção de garantia em cópias substanciais. A licença do código não concede direitos sobre a marca, o hexágono V2, as artes do Kamuy Café ou marcas de terceiros. PayPal é marca de seu titular. O QR aponta ao destino de contribuição existente. Não há JPEG oficial do PayPal no pacote.

Avisos e textos de licença em docs/, exceto quando indicado runtime/.

## Aplicativo-base

- CPython 3.14.11 x64 — Python Software Foundation e colaboradores. Ver runtime/LICENSE.txt, inclusive avisos históricos e das bibliotecas incorporadas. A distribuição é reduzida em relação ao runtime de origem.
- Pillow 13.0.0 — Secret Labs AB, Fredrik Lundh e colaboradores. MIT-CMU e avisos de codecs em runtime/Lib/site-packages/pillow-13.0.0.dist-info/licenses e sboms. A extensão opcional _imagingft foi omitida na OS014C.
- Qt 6.12.1, PySide6 Essentials 6.12.1 e Shiboken6 6.12.1 — The Qt Company e respectivos titulares. Instalação independente pelo usuário. Uso pela via LGPLv3, com avisos próprios para terceiros e traduções. QtCore, QtGui, QtWidgets, QtSvg, qwindows, qsvg e qsvgicon são carregados dinamicamente. Incluem libpng 1.6.59. Ver LGPL-3.0.txt, GPL-3.0.txt, licencas-qt, metadados licenses e sboms dos wheels. Ver FONTES-LGPL.md para substituição, fontes e limites da comprovação.
- Microsoft .NET Framework 4.x e Visual C++ Redistributable v14 x64 são pré-requisitos do sistema. Nenhum instalador ou DLL desses runtimes é fornecido pelo projeto.

## Instalações opcionais separadas

- Real-ESRGAN — Xintao Wang, Liangbin Xie, Chao Dong e Ying Shan. Código BSD-3-Clause. Adaptador Real-ESRGAN NCNN Vulkan, código MIT. Motor Windows 20220424 do release v0.2.5.0. ncnn, Tencent e titulares conforme revisão, BSD-3-Clause. Ver upscale-licenses. Ainda faltam confirmação da composição estática e direitos dos pares x4plus, x4plus-anime e animevideov3 x2, x3 e x4. A assinatura de hash não comprova direitos sobre pesos, conversões, vcomp140.dll ou demais binários.
- U²-NetP — Xuebin Qin e colaboradores. Código U-2-Net Apache-2.0. Exportação ONNX obtida pela distribuição rembg de Daniel Gatis, código MIT. Ver LICENSE-U2Net.txt e LICENSE-rembg.txt. Direitos do modelo e conversão permanecem em aberto.
- Microsoft ONNX Runtime DirectML 1.24.4 — MIT para o runtime e termos específicos dos componentes. Microsoft.AI.DirectML 1.15.4, NuGet oficial, sujeito aos termos de DirectML/LICENSE.txt, especialmente §1(a), e demais avisos na mesma pasta. A permissão para incorporação em aplicativos de aprendizado de máquina no Windows não libera separadamente os runtimes MSVC.
- NumPy 2.4.3 e bibliotecas numéricas incorporadas, packaging 26.0, protobuf 6.33.5, flatbuffers 25.12.19, SymPy 1.14.0 e mpmath 1.3.0. Avisos e licenças individuais em avisos-fundo, preservados como referência às instalações opcionais. NumPy depende de cópia privada de MSVCP. Manter os avisos dos fornecedores.

## Estado de distribuição

O ZIP contém o editor, sem motores, modelos, catálogo interno, Qt, PySide6, Shiboken6 ou bibliotecas MSVC. Os binários de interface são obtidos separadamente pelo usuário. Não redistribua uma pasta preparada sem reavaliar as condições de todos os componentes. O gerenciador baixa os componentes opcionais dos fornecedores mediante solicitação. Aplicam-se os respectivos termos. A licença do código não garante direitos de redistribuição dos pesos.
