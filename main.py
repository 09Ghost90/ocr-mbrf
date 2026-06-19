# requirements.txt
# paddleocr
# opencv-python
# pillow
# pandas
# python-dateutil

import logging
import os
from pathlib import Path

import cv2
import pandas as pd
import re
from dateutil.parser import parse as parse_date
from paddleocr import PaddleOCR

# ========================= CONFIGURAÇÃO =========================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s'
)

# ======================= INICIALIZAÇÃO OCR =======================
ocr = None
preferred_langs = ["en", "ar"]  # inglês primeiro, depois árabe se necessário

for lang in preferred_langs:
    try:
        ocr = PaddleOCR(
            use_textline_orientation=True,   # substitui use_angle_cls
            lang=lang,
            # show_log=False  # removido (causa erro em versões recentes)
            # Outras opções úteis:
            # det=True,
            # rec=True,
            # cpu_threads=4,
            # enable_mkldnn=True  # se estiver em CPU
        )
        logging.info(f"PaddleOCR inicializado com sucesso - lang={lang}")
        break
    except Exception as e:
        logging.warning(f"Falha ao inicializar com lang={lang}: {e}")

if ocr is None:
    raise RuntimeError("Não foi possível inicializar o PaddleOCR com nenhum idioma.")

# ========================= FUNÇÕES =========================
def preprocess_image(image_path):
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Não foi possível ler a imagem: {image_path}")

    # Conversão para cinza + CLAHE (muito bom para etiquetas)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=4.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    
    # Volta para 3 canais (PaddleOCR espera BGR)
    enhanced_bgr = cv2.cvtColor(enhanced, cv2.COLOR_GRAY2BGR)
    return enhanced_bgr


def extract_label_info(image_path):
    try:
        processed = preprocess_image(image_path)
    except Exception as e:
        logging.error(f"Erro no pré-processamento {image_path}: {e}")
        return _empty_result(image_path)

    try:
        result = ocr.ocr(processed, cls=True)
    except Exception as e:
        logging.error(f"Erro no OCR {image_path}: {e}")
        return _empty_result(image_path)

    # Extrai texto
    lines = []
    confidences = []
    if result and result[0]:
        for line in result[0]:
            lines.append(line[1][0])
            if len(line[1]) > 1:
                confidences.append(line[1][1])

    full_text = " ".join(lines)
    confianca_media = sum(confidences) / len(confidences) if confidences else 0.0

    info = {
        "arquivo": os.path.basename(image_path),
        "texto_bruto": full_text,
        "data_producao": None,
        "data_validade": None,
        "peso_liquido": None,
        "sigla_produto": None,
        "lote": None,
        "sif": None,
        "confianca_media": round(confianca_media, 4)
    }

    # === Extrações com Regex ===
    # Datas (vários formatos comuns)
    date_pattern = r'(\d{2}[/.-]\d{2}[/.-]\d{4}|\d{4}[/.-]\d{2}[/.-]\d{2})'
    dates = re.findall(date_pattern, full_text)
    
    for d in dates:
        try:
            dt = parse_date(d.replace('.', '/'), dayfirst=True, fuzzy=True)
            formatted = dt.strftime("%d/%m/%Y")
            
            # Heurística simples: primeira data costuma ser produção
            if info["data_producao"] is None:
                info["data_producao"] = formatted
            else:
                info["data_validade"] = formatted  # segunda data = validade
        except:
            continue

    # Peso líquido
    peso_match = re.search(r'(\d+[.,]\d{1,3})\s*(?:kg|KG)', full_text, re.I)
    if peso_match:
        info["peso_liquido"] = peso_match.group(1).replace(',', '.')

    # Sigla do produto
    sigla_match = re.search(r'(CWSZ|CTSZ|CDSZ|CDSFOM?)\s*1?CX?\d+', full_text, re.I)
    if sigla_match:
        info["sigla_produto"] = sigla_match.group(0).upper()

    # Lote (melhorar conforme seus exemplos)
    lote_match = re.search(r'Lote[:\s]*([A-Z0-9-]+)', full_text, re.I)
    if lote_match:
        info["lote"] = lote_match.group(1)

    return info


def _empty_result(image_path):
    return {
        "arquivo": os.path.basename(image_path),
        "texto_bruto": "",
        "data_producao": None,
        "data_validade": None,
        "peso_liquido": None,
        "sigla_produto": None,
        "lote": None,
        "sif": None,
        "confianca_media": 0.0
    }


# ======================= PROCESSAMENTO EM LOTE =======================
def process_folder(folder_path, output_path="resultado_ocr_etiquetas.xlsx"):
    folder = Path(folder_path)
    results = []

    image_files = list(folder.glob("*.jpg")) + list(folder.glob("*.jpeg")) + list(folder.glob("*.png"))
    
    for img_path in image_files:
        logging.info(f"Processando: {img_path.name}")
        info = extract_label_info(str(img_path))
        results.append(info)

    df = pd.DataFrame(results)
    df.to_excel(output_path, index=False)
    logging.info(f"Processamento concluído! {len(results)} imagens → {output_path}")
    
    return df


if __name__ == '__main__':
    try:
        process_folder('fotos_etiquetas')
    except Exception as e:
        logging.exception("Erro fatal durante execução")