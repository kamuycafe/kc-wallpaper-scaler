<p align="center"><img src="assets/V2.png" width="96" alt="KC Wallpaper Scaler"></p>

# KC Wallpaper Scaler 2.0.0

[English](README.en.md) · [Histórico](CHANGELOG.md) · [Créditos](docs/licencas.md) · [Fontes LGPL](docs/FONTES-LGPL.md)

Prepare papéis de parede no Windows x64. Recorte em dimensões exatas, compare versões, aplique sua marca e exporte várias imagens de uma vez.

**Código-fonte e documentação.** O pacote portátil ainda não está disponível ao público. Os exemplos de IA do manual exigem componentes separados que não acompanham este repositório.

![Fila e prévia](docs/images/03-Interface.png)

| Recorte exato | Prévia do carimbo |
| --- | --- |
| ![Recorte exato](docs/images/06-Recorte-exato.png) | ![Prévia do carimbo](docs/images/10-Carimbo.png) |

<p align="center">
  <a href="docs/KC-Wallpaper-Scaler-2.0-Manual.pdf"><img src="docs/images/manual.png" width="360" alt="Capa do manual"></a><br>
  <a href="docs/KC-Wallpaper-Scaler-2.0-Manual.pdf">Manual de operação e bancada · PDF</a>
</p>

## Abrir

Extraia o ZIP em uma pasta gravável. Abra **KC Wallpaper Scaler.exe** ou **Iniciar.cmd**. Mantenha o runtime junto ao executável. Preserve a pasta **data** ao atualizar.

## Usar

1. Arraste arquivos PNG, JPEG ou WebP para a janela ou clique em **Abrir imagens**. A fila mostra as miniaturas e as dimensões corrigidas pela orientação EXIF. **Arquivo → Importar pasta** inclui imagens compatíveis no primeiro nível da pasta e informa itens ignorados, repetidos ou com falha. A caneca animada indica que a importação está em andamento. Use **Cancelar** para interromper. Use Ctrl ou Shift com o clique para selecionar vários itens, ou use **Selecionar todas** para marcar ou limpar a seleção.
2. Em **Upscale**, selecione o modelo e a ampliação, ou deixe **Pular**. **Gerar imagem** habilita a comparação com divisor e mantém o resultado disponível para os outros módulos. Use o zoom e arraste com o botão direito ou do meio para inspecionar. Use **Exportar apenas ampliação** na aba Exportação para salvar o resultado da IA antes dos ajustes de recorte e carimbo.
3. Em **Recorte**, escolha uma proporção na grade para ativar o recorte. O **Recorte exato**, padrão, usa um quadro fixo do tamanho da saída. Arraste para posicioná-lo. Se faltar espaço, gere uma ampliação ou selecione **Recorte proporcional** para usar alças e redimensionamento. Nesse modo, **Livre** permite ajustar largura e altura independentemente. Desmarque **Ativar recorte** para preservar o enquadramento. As imagens sem revisão individual usam enquadramento central. Os presets usam 1080, 1440 ou 2160 px no lado menor. A resolução personalizada define a proporção do quadro para evitar deformação. Para redimensionar mantendo o enquadramento, deixe o recorte desligado e escolha um preset. O aviso indica quando a saída exige interpolação.
4. Em **Fundo**, preserve o original, remova o fundo ou substitua por uma cor sólida. Instale o componente opcional com **Baixar componentes** para usar os dois últimos modos. Clique em **Aplicar fundo** para comparar. Cor e transparência reutilizam a máscara. O fundo também pode ser aplicado ao exportar a seleção.
5. Em **Carimbo**, abra **Gerenciar perfis**, crie um perfil com um logotipo e ajuste posição, tamanho, opacidade, margem e contorno. A **Prévia final** se abre e acompanha as mudanças automaticamente. Margem e contorno têm passos de 0,1%. O tamanho, a margem e o contorno usam o lado menor da saída como referência. A opacidade vale para a composição inteira. Um contorno de 0% desativa essa camada.
6. Em **Exportação**, escolha o formato, a qualidade quando disponível e o destino. Exporte a imagem atual ou use **Exportar seleção** para processar os itens marcados. Os nomes ganham um sufixo numérico quando já existem. PNG e WebP preservam o alfa. Se houver transparência, JPEG pede PNG, WebP ou fundo sólido. O controle de qualidade aparece apenas para JPEG e WebP.

A fila aceita novos recortes e versões durante a sessão. Resultados ampliados são reaproveitados por imagem, modelo e fator. A pasta **data** guarda as preferências, os perfis, as cópias de logotipos e os logs. A fila, os recortes e as ampliações intermediárias duram até sair do aplicativo.

## Idioma

O KC Wallpaper Scaler detecta um idioma compatível na interface do Windows e usa inglês quando não há correspondência. Use **Configurações → Idioma** para trocar imediatamente e guardar a preferência. Os catálogos são locais e a troca funciona offline.

## Contribuição voluntária

**Contribuir**, no cabeçalho ou no menu **Ajuda**, abre a janela com o botão do PayPal e um QR para escanear com o celular. O aplicativo funciona sem contribuição e a janela pode ser consultada offline. O botão abre a página externa somente quando acionado.

## Menus e atalhos

**Ctrl+O** abre imagens, **Ctrl+Shift+O** importa os arquivos compatíveis de uma pasta, **Ctrl+E** exporta a imagem selecionada e **Ctrl+Shift+E** exporta os itens selecionados e **Ctrl+A**, com foco na fila, seleciona todas as imagens. **Ctrl+Shift+P** abre os perfis de carimbo. **F1** abre o manual. O menu Arquivo também permite exportar a imagem original ou somente a ampliação.

## Componentes opcionais

A edição básica funciona sem IA. Em homologação interna, use **Baixar componentes** para instalar Ampliação por IA (45,5 MB) e Remoção de fundo (252,3 MB). Após instalar, a inferência é local. A ampliação usa Vulkan e o fundo usa DirectML ou CPU. Os downloads ficam bloqueados sem o catálogo interno. O pacote não está autorizado para publicação.

## Reconstrução no Windows

Use o PowerShell na raiz dos fontes. Execute ./montar.ps1 -Runtime "C:\referencia\runtime" -Destino "C:\saida\KC-Wallpaper-Scaler-2.0-win-x64" indicando o runtime original da montagem homologada e uma pasta nova. O script compara runtime.sha256 e usa o compilador do .NET Framework 4.x. Este caminho recompõe a versão de referência. Para usar bibliotecas modificadas, substitua-as após montar conforme docs/FONTES-LGPL.md. Os hashes da receita não são impostos na inicialização. A montagem não baixa arquivos nem inclui o catálogo interno.

Para regenerar os catálogos após editar translations/messages.tsv, execute runtime\python.exe -IB translations\build_catalogs.py CAMINHO_DO_LRELEASE em uma cópia de trabalho, com lrelease compatível. Teste o zoom e Sobre com o Python portátil e test.py. Os testes usam preferências temporárias. Não commite data, componentes instalados, builds ou logs.
