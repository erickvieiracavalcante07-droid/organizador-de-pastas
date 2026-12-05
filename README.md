Organizador de Pastas

Organizador de Pastas

Programa para Windows que organiza os arquivos soltos de uma pasta por tipo, por data ou pelas suas próprias regras. Você vê o que vai acontecer antes de mover qualquer coisa e pode desfazer depois.

Site: https://organizador-de-pastas.netlify.app/

Baixar: organizador_janela.exe (versão 0.2 beta, um único arquivo, sem instalação)

Novidades da versão 0.2
Organização por data: separe por tipo, por tipo e data (ano e mês) ou só por data.
Regras próprias: defina, por exemplo, que arquivos com "comprovante" no nome vão para a pasta Comprovantes.
Modo claro e escuro: a janela foi redesenhada e acompanha o tema do Windows, ou você escolhe com um clique.
Barra de progresso e resumo: acompanhe o andamento e veja no fim quantos arquivos foram para cada pasta.
Como usar
Baixe o organizador_janela.exe e dê dois cliques para abrir.
A pasta Downloads já vem selecionada. Clique em Escolher... para usar outra.
Na lista Organizar, escolha o modo: Por tipo, Por tipo e data (ano/mês) ou Só por data (ano/mês).
Se quiser, clique em Regras... para criar as suas.
Clique em Simular para ver o que seria movido, sem mexer em nada.
Clique em Organizar para mover os arquivos de verdade.
Se se arrepender, clique em Desfazer logo em seguida.
Os modos
Modo	Exemplo de resultado
Por tipo	Imagens\foto.jpg
Por tipo e data (ano/mês)	Imagens\2025\03\foto.jpg
Só por data (ano/mês)	2025\03\foto.jpg

A data usada é a de modificação do arquivo.

Regras próprias

Em Regras..., escreva um trecho do nome do arquivo e a pasta de destino. Maiúsculas e minúsculas não importam. As regras valem antes das pastas por tipo e ficam salvas em %APPDATA%\OrganizadorDePastas\config.json, junto com o tema, a última pasta e o último modo usados.

No modo "Só por data", os arquivos sem regra vão direto para ano e mês, e os que têm regra vão para a pasta da regra, também separados por ano e mês.

Para onde cada arquivo vai
Pasta	Extensões
Imagens	.jpg .jpeg .png .gif .bmp .webp .svg .ico
Videos	.mp4 .mkv .avi .mov .wmv .flv .webm
Musicas	.mp3 .wav .flac .ogg .m4a .aac
Documentos	.pdf .doc .docx .txt .xls .xlsx .ppt .pptx .csv .odt
Compactados	.zip .rar .7z .tar .gz
Programas	.exe .msi .bat
Outros	todo o resto

As subpastas são criadas na hora, se ainda não existirem.

Cuidados do programa
Simula antes: mostra a lista completa do que seria movido.
Desfaz a última organização: devolve cada arquivo ao lugar de origem e apaga as pastas vazias que ele mesmo criou, incluindo as de ano e mês. O histórico guarda só a última organização e se perde ao fechar a janela.
Nunca sobrescreve: se já existe um arquivo com o mesmo nome, o novo vira nome (1).
Respeita downloads em andamento: arquivos .crdownload, .part e .tmp ficam onde estão. Também ignora desktop.ini e Thumbs.db.
Só mexe nos arquivos soltos: as subpastas que você já tem não são tocadas.
Aviso do Windows

O Windows costuma avisar sobre programas novos que ainda não têm assinatura digital. Se aparecer "O Windows protegeu seu computador", clique em Mais informações e depois em Executar assim mesmo.

Código-fonte

O programa é escrito em Python, com Tkinter.

Rodar pelo código (precisa do Python instalado no Windows):

py organizador_janela.py

Deixe o organizador_icone.ico na mesma pasta para a janela mostrar o ícone.

Gerar o .exe:

py -m pip install pyinstaller
py -m PyInstaller --clean --onefile --noconsole --icon=organizador_icone.ico --add-data "organizador_icone.ico;." organizador_janela.py

O programa fica em dist\organizador_janela.exe.

Feito por Erick. Versão 0.2 beta.
