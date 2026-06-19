# 🏷️ OCR de Etiquetas — Pipeline de Extração para Excel

Pipeline de visão computacional para leitura automática de **crocris (etiquetas físicas)** de documentos, extraindo campos estruturados e exportando para planilha Excel.

---

## 📌 Visão Geral do Pipeline

```
┌─────────────────────┐
│  📁 Pasta de Imagens │  fotos_etiquetas/  (*.jpg, *.jpeg, *.png)
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│  🖼️  Pré-processamento│  Conversão para cinza + CLAHE (equalização adaptativa)
│     (OpenCV)        │  → melhora contraste de etiquetas desgastadas ou mal iluminadas
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│  🔍  OCR            │  PaddleOCR (lang: en / ar)
│     (PaddleOCR)     │  → detecção de linhas de texto + reconhecimento + score de confiança
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│  🧠  Extração       │  Regex sobre o texto bruto
│     (Regex)         │  → datas, peso, sigla do produto, lote, SIF
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│  📊  Exportação     │  pandas → resultado_ocr_etiquetas.xlsx
│     (pandas)        │  Uma linha por imagem processada
└─────────────────────┘
```

---

## 🔧 Dependências

| Biblioteca | Função |
|---|---|
| `paddleocr` | Motor de OCR (detecção + reconhecimento de texto) |
| `opencv-python` | Leitura e pré-processamento de imagens |
| `pillow` | Suporte a formatos de imagem para o PaddleOCR |
| `pandas` | Estruturação e exportação dos dados para Excel |
| `python-dateutil` | Parsing robusto de datas em múltiplos formatos |

### Instalação

```bash
pip install -r requirements.txt
```

---

## 📂 Estrutura Esperada

```
ocr/
├── main.py                         # Script principal
├── fotos_etiquetas/                # Pasta com as imagens das etiquetas
│   ├── etiqueta_001.jpg
│   ├── etiqueta_002.png
│   └── ...
└── resultado_ocr_etiquetas.xlsx    # Saída gerada automaticamente
```

---

## ⚙️ Detalhamento das Etapas

### 1. Pré-processamento de Imagem (`preprocess_image`)

```
Imagem BGR → Cinza → CLAHE → BGR (para PaddleOCR)
```

- **CLAHE** (*Contrast Limited Adaptive Histogram Equalization*): equaliza o contraste de forma localizada, ideal para etiquetas com iluminação desuniforme ou desgastadas.
- `clipLimit=4.0` e `tileGridSize=(8,8)` balanceiam nitidez sem introduzir ruído excessivo.

### 2. OCR (`extract_label_info`)

- Inicializa o `PaddleOCR` com orientação automática de texto (`use_textline_orientation=True`).
- Tenta o idioma **inglês** primeiro; cai para **árabe** caso falhe (etiquetas de exportação para países árabes).
- Retorna texto de cada linha detectada + **score de confiança por token**.

### 3. Extração de Campos (Regex)

| Campo | Padrão Regex | Exemplo |
|---|---|---|
| `data_producao` | `DD/MM/YYYY` ou `YYYY-MM-DD` | `12/03/2025` |
| `data_validade` | Segunda data encontrada | `12/09/2025` |
| `peso_liquido` | `NNN.NNN kg` | `25.000 kg` |
| `sigla_produto` | `CWSZ`, `CTSZ`, `CDSZ`, `CDSFOM` + código | `CWSZ1CX10` |
| `lote` | `Lote: XXXXXX` | `Lote: A2B345` |
| `sif` | *(a implementar)* | `SIF 1234` |

> **Heurística de datas:** a primeira data encontrada no texto é atribuída à produção; a segunda, à validade.

### 4. Processamento em Lote (`process_folder`)

- Varre a pasta de entrada buscando `*.jpg`, `*.jpeg` e `*.png`.
- Processa cada imagem individualmente e agrega os resultados em um `DataFrame`.
- Exporta para `.xlsx` com `pandas.to_excel`.

---

## 🚀 Como Usar

```bash
# 1. Coloque as imagens das etiquetas na pasta
mkdir fotos_etiquetas
cp /caminho/das/fotos/*.jpg fotos_etiquetas/

# 2. Execute o pipeline
python main.py
```

O arquivo `resultado_ocr_etiquetas.xlsx` será gerado no diretório atual.

---

## 📋 Colunas do Excel de Saída

| Coluna | Tipo | Descrição |
|---|---|---|
| `arquivo` | string | Nome do arquivo de origem |
| `texto_bruto` | string | Todo o texto extraído pelo OCR concatenado |
| `data_producao` | string | Data de produção no formato `DD/MM/YYYY` |
| `data_validade` | string | Data de validade no formato `DD/MM/YYYY` |
| `peso_liquido` | float (str) | Peso em kg |
| `sigla_produto` | string | Código do produto detectado |
| `lote` | string | Número do lote |
| `sif` | string | Número SIF *(a implementar)* |
| `confianca_media` | float | Score médio de confiança do OCR (0–1) |

---

## 🗺️ Próximos Passos

- [ ] Adicionar padrão regex para campo **SIF**
- [ ] Suporte a **PDF** (extração de frames ou páginas como imagem)
- [ ] Interface de revisão manual para linhas com `confianca_media < 0.7`
- [ ] Parametrização via CLI (`argparse`) para pasta de entrada e arquivo de saída
- [ ] Testes unitários para as funções de extração

---

## 📝 Logs

O pipeline emite logs estruturados no stdout:

```
2026-06-19 09:52:00 | INFO    | PaddleOCR inicializado com sucesso - lang=en
2026-06-19 09:52:01 | INFO    | Processando: etiqueta_001.jpg
2026-06-19 09:52:03 | INFO    | Processando: etiqueta_002.jpg
2026-06-19 09:52:10 | INFO    | Processamento concluído! 2 imagens → resultado_ocr_etiquetas.xlsx
```
