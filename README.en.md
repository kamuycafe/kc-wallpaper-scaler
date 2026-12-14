<p align="center"><img src="assets/V2.png" width="96" alt="KC Wallpaper Scaler"></p>

# KC Wallpaper Scaler 2.0.2

[Download for Windows x64](https://github.com/kamuycafe/kc-wallpaper-scaler/releases/download/v2.0.2/KC-Wallpaper-Scaler-2.0.2-win-x64.zip) · [SHA-256](https://github.com/kamuycafe/kc-wallpaper-scaler/releases/download/v2.0.2/SHA256SUMS.txt)

[Português](README.md) · [Changes](CHANGELOG.md) · [Notices](THIRD_PARTY_NOTICES.md)

Prepare wallpapers on Windows x64. Crop to exact dimensions, compare versions, add your watermark and export multiple images at once.

The AI workflows in the manual require separate components that are not included in this repository.

![Queue and preview](docs/images/03-Interface.png)

| Exact crop | Watermark preview |
| --- | --- |
| ![Exact crop](docs/images/06-Recorte-exato.png) | ![Watermark preview](docs/images/10-Carimbo.png) |

<p align="center">
  <a href="docs/KC-Wallpaper-Scaler-2.0-Manual.pdf"><img src="docs/images/manual.png" width="360" alt="Manual cover"></a><br>
  <a href="docs/KC-Wallpaper-Scaler-2.0-Manual.pdf">Illustrated manual · PDF in Portuguese</a>
</p>

## First run on Windows x64

1. Check the ZIP SHA-256, back up data and extract to a new writable folder.
2. Double-click **Iniciar.cmd** in the extracted folder each time you launch the app. Keep all files together. The script starts the editor directly with portable Python. Preparar dependencias.exe handles missing prerequisites only. If prompted, choose **Instalar e abrir** to install or **Agora não** to cancel. To add a desktop shortcut, select **Criar atalho na Área de Trabalho** before installation. Keep the extracted folder in place. Setup uses .NET Framework 4.x. The official Visual C++ x64 installer may request elevation or a restart. Check the Microsoft publisher and follow Windows security prompts.
3. Wait for Qt for Python 6.12.1 (83.2 MB). For offline setup with compatible Visual C++ already installed, put both original files listed in [WHEELS-QT.json](docs/WHEELS-QT.json) in wheels beside Iniciar.cmd. If present, this directory is the only source used.
4. On failure check connectivity, write access and [Visual C++ x64](https://aka.ms/vc14/vc_redist.x64.exe). Use **Preparar.cmd** only for Qt recovery. Discard mismatched downloads and check the official release.
5. These instructions supersede setup in the 2.0 manual. Do not redistribute the prepared folder. To uninstall, back up your data and delete the portable folder. Keep shared system libraries.

To create or restore the shortcut after setup, choose **Help → Create desktop shortcut**. The **KC Wallpaper Scaler** shortcut opens **Iniciar.cmd** with the official icon. Existing shortcuts with the same name are preserved. If you moved the folder, rename the old shortcut before creating a new one.

## Portable use

Extract the entire ZIP to a writable directory. Start Iniciar.cmd. Keep the runtime folder beside the launcher. Back up data before updating. The app includes nine interface languages. Use Settings to change the language.

Open PNG, JPEG or WebP images with Ctrl+O or import a folder with Ctrl+Shift+O. Use Ctrl or Shift to select images. Leave upscaling on Skip to edit without AI. Choose an exact crop for fixed output pixels or a proportional crop for resizing. Use the wheel over the preview to zoom. Drag with the middle or right mouse button to pan. Configure watermark profiles and export to a separate folder. Ctrl+E exports the current image and Ctrl+Shift+E exports the selection. PNG and WebP retain transparency.

AI upscaling uses Real-ESRGAN NCNN Vulkan. Background removal uses U²-NetP with ONNX Runtime and DirectML or CPU. Use Download components to install each option separately with SHA-256 verification. Review provider terms in docs/licencas.md. Once installed, both work offline. Installed components run locally. The PayPal link opens an external website only if clicked.

## Building

Use Windows PowerShell with the .NET Framework 4.x compiler. Run ./montar.ps1 -Runtime C:\reference\runtime -Destino C:\out\KC-Wallpaper-Scaler-2.0.2-win-x64 with a clean reference runtime matching runtime.sha256 and a new output folder. This is a packaging recipe, not a source build of every upstream dependency. The application does not enforce runtime hashes at launch. To replace Qt or the Python bindings, close the app and swap a coherent ABI-compatible set in runtime/Lib/site-packages/kc-qt on a working copy. See [source and replacement instructions](docs/FONTES-LGPL.md).

The MIT license covers the original application code. Branding, artwork, external binaries and model rights are separate.

