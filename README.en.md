<p align="center"><img src="assets/V2.png" width="96" alt="KC Wallpaper Scaler"></p>

# KC Wallpaper Scaler 2.0.0

[Português](README.md) · [Changes](CHANGELOG.md) · [Notices](THIRD_PARTY_NOTICES.md)

Prepare wallpapers on Windows x64. Crop to exact dimensions, compare versions, add your watermark and export multiple images at once.

**Source code and documentation.** The portable build is not yet publicly available. The AI workflows in the manual require separate components that are not included in this repository.

![Queue and preview](docs/images/03-Interface.png)

| Exact crop | Watermark preview |
| --- | --- |
| ![Exact crop](docs/images/06-Recorte-exato.png) | ![Watermark preview](docs/images/10-Carimbo.png) |

<p align="center">
  <a href="docs/KC-Wallpaper-Scaler-2.0-Manual.pdf"><img src="docs/images/manual.png" width="360" alt="Manual cover"></a><br>
  <a href="docs/KC-Wallpaper-Scaler-2.0-Manual.pdf">Illustrated manual · PDF in Portuguese</a>
</p>

## Portable use

Extract the entire ZIP to a writable directory. Start KC Wallpaper Scaler.exe or Iniciar.cmd. Keep the runtime folder beside the launcher. Back up data before updating. The app includes nine interface languages. Use Settings to change the language.

Open PNG, JPEG or WebP images with Ctrl+O or import a folder with Ctrl+Shift+O. Use Ctrl or Shift to select images. Leave upscaling on Skip to edit without AI. Choose an exact crop for fixed output pixels or a proportional crop for resizing. Use the wheel over the preview to zoom. Drag with the middle or right mouse button to pan. Configure watermark profiles and export to a separate folder. Ctrl+E exports the current image and Ctrl+Shift+E exports the selection. PNG and WebP retain transparency.

AI upscaling uses Real-ESRGAN NCNN Vulkan. Background removal uses U²-NetP with ONNX Runtime and DirectML or CPU. These components are installed separately only in internal testing. Downloads are disabled in the restricted package. Installed components run locally. The PayPal link opens an external website only if clicked.

## Building

Use Windows PowerShell with the .NET Framework 4.x compiler. Run ./montar.ps1 -Runtime C:\reference\runtime -Destino C:\out\KC-Wallpaper-Scaler-2.0-win-x64 with a clean reference runtime matching runtime.sha256 and a new output folder. This is a packaging recipe, not a source build of every upstream dependency. The application does not enforce runtime hashes at launch. To replace Qt or the Python bindings, close the app and swap a coherent ABI-compatible set in runtime/Lib/site-packages on a working copy. See [source and replacement instructions](docs/FONTES-LGPL.md).

The MIT license covers the original application code. Branding, artwork, external binaries and model rights are separate. Do not distribute the candidate pending clearance.
