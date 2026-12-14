"""Offline help content rendered in the same language as the interface."""
from .i18n import tr


def section(title, text):
    return f"## {title}\n\n{text}"


def manual():
    return "\n\n".join((
        section(tr("Abrir imagens"), tr("Abra imagens PNG, JPEG ou WebP ou arraste-as para a fila. Use Ctrl ou Shift para selecionar vários itens.")),
        section(tr("Upscale"), tr("Escolha o modelo e o fator, depois clique em Gerar imagem. Arraste o divisor e use o zoom para comparar.")),
        section(tr("Recorte"), tr("Use o recorte exato para definir uma área em pixels ou o proporcional para ajustar o enquadramento com as alças.")),
        section(tr("Fundo"), tr("O componente opcional Baixar componentes permite remover o fundo ou aplicar uma cor sólida. Após a instalação, o processamento é local.")),
        section(tr("Carimbo"), tr("Selecione um perfil de carimbo e ajuste a posição, a opacidade e o contorno na prévia.")),
        section(tr("Exportação"), tr("Escolha a pasta e o formato. Use Exportar seleção para processar vários itens. Para preservar transparência, use PNG ou WebP.")),
    ))


def credits():
    return "\n\n".join((
        tr("Licença MIT para o código do KC Wallpaper Scaler. Os componentes de terceiros mantêm suas próprias licenças."),
        tr("Desenvolvido por Urso & Rina"),
        tr("Com assistência de implementação do Codex"),
        "- Real-ESRGAN NCNN Vulkan · Xintao Wang, Liangbin Xie, Chao Dong, Ying Shan · MIT; Real-ESRGAN · BSD-3-Clause",
        "- NCNN · Tencent · BSD-3-Clause",
        "- U²-NetP · Xuebin Qin et al. · U-2-Net: Apache-2.0; ONNX: rembg (Daniel Gatis)",
        "- ONNX Runtime · Microsoft · MIT; DirectML · Microsoft",
        "- Python · Python Software Foundation; PySide6 / Qt · The Qt Company · LGPLv3; Pillow · MIT-CMU",
        tr("Os avisos completos estão na pasta docs do pacote portátil."),
    ))
