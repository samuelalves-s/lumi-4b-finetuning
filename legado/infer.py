import os
import pandas as pd
import numpy as np
import torch
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from peft import PeftModel

# Importação das funções centralizadas no src/dataset.py
from src.dataset import parse_text_column, format_input

# Configurações Globais de Inferência
# Caminhos configuráveis por variável de ambiente (padrões = execução local)
MODEL_NAME = os.environ.get("BASE_MODEL", "microsoft/deberta-v3-base")
DATA_DIR = os.environ.get("DATA_DIR", ".")
WEIGHTS_DIR = os.environ.get("WEIGHTS_DIR", "weights")
OUTPUT_PATH = os.environ.get("OUTPUT_PATH", "submission.csv")
MAX_LEN = 512
BATCH_SIZE = 16
NFOLDS = 5
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

class InferArenaDataset(Dataset):
    """
    Dataset específico de inferência que gera duas versões da mesma amostra:
    1. Ordem original (A, B)
    2. Ordem invertida (B, A) para Test-Time Augmentation (TTA)
    """
    def __init__(self, df, tokenizer, max_len=512):
        self.df = df.reset_index(drop=True)
        self.tokenizer = tokenizer
        self.max_len = max_len

    def __len__(self):
        return len(self.df)

    def __getitem__(self, idx):
        row = self.df.iloc[idx]
        prompt = row['prompt']
        resp_a = row['response_a']
        resp_b = row['response_b']

        # Utiliza a função importada de src/dataset.py
        text_ab = format_input(prompt, resp_a, resp_b, self.tokenizer, self.max_len)
        text_ba = format_input(prompt, resp_b, resp_a, self.tokenizer, self.max_len)

        enc_ab = self.tokenizer(text_ab, max_length=self.max_len, padding="max_length", truncation=True, return_tensors="pt")
        enc_ba = self.tokenizer(text_ba, max_length=self.max_len, padding="max_length", truncation=True, return_tensors="pt")

        return {
            'input_ids_ab': enc_ab['input_ids'].squeeze(0),
            'attention_mask_ab': enc_ab['attention_mask'].squeeze(0),
            'input_ids_ba': enc_ba['input_ids'].squeeze(0),
            'attention_mask_ba': enc_ba['attention_mask'].squeeze(0)
        }

def load_fold_model(model_name, weight_path):
    """
    Carrega o modelo base e acopla os adaptadores LoRA salvos do Fold correspondente.
    """
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    base_model = AutoModelForSequenceClassification.from_pretrained(
        model_name,
        num_labels=3,
        torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32
    )
    
    model = PeftModel.from_pretrained(base_model, weight_path)
    model.eval()
    return model, tokenizer

def main():
    print(f"Iniciando inferência com {NFOLDS} Folds e TTA...")
    
    test_df = pd.read_csv(os.path.join(DATA_DIR, "test.csv"))
    print(f"Total de amostras de teste: {len(test_df)}")

    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    test_dataset = InferArenaDataset(test_df, tokenizer, max_len=MAX_LEN)
    test_loader = DataLoader(test_dataset, batch_size=BATCH_SIZE, shuffle=False, num_workers=2)

    final_predictions = np.zeros((len(test_df), 3))
    active_folds = 0

    for fold in range(NFOLDS):
        weight_path = os.path.join(WEIGHTS_DIR, f"deberta_fold_{fold}")
        if not os.path.exists(weight_path):
            print(f"Aviso: Caminho {weight_path} não encontrado. Pulando este fold...")
            continue

        print(f"Processando FOLD {fold + 1}/{NFOLDS}...")
        model, _ = load_fold_model(MODEL_NAME, weight_path)
        model.to(DEVICE)

        fold_preds = []

        with torch.no_grad():
            for batch in test_loader:
                # Forward Pass 1: Ordem (A, B)
                ids_ab = batch['input_ids_ab'].to(DEVICE)
                mask_ab = batch['attention_mask_ab'].to(DEVICE)
                logits_ab = model(input_ids=ids_ab, attention_mask=mask_ab).logits
                probs_ab = F.softmax(logits_ab, dim=-1).cpu().numpy()

                # Forward Pass 2: Ordem (B, A)
                ids_ba = batch['input_ids_ba'].to(DEVICE)
                mask_ba = batch['attention_mask_ba'].to(DEVICE)
                logits_ba = model(input_ids=ids_ba, attention_mask=mask_ba).logits
                probs_ba = F.softmax(logits_ba, dim=-1).cpu().numpy()

                # Reconciliação TTA para anular o position bias
                p_a = (probs_ab[:, 0] + probs_ba[:, 1]) / 2.0
                p_b = (probs_ab[:, 1] + probs_ba[:, 0]) / 2.0
                p_tie = (probs_ab[:, 2] + probs_ba[:, 2]) / 2.0

                batch_probs = np.column_stack([p_a, p_b, p_tie])
                fold_preds.append(batch_probs)

        fold_preds = np.vstack(fold_preds)
        final_predictions += fold_preds
        active_folds += 1

    # Calcula a média real dividindo pelo número de Folds efetivamente processados
    if active_folds > 0:
        final_predictions /= active_folds
    else:
        raise RuntimeError("Nenhum modelo de Fold foi encontrado na pasta 'weights/'!")

    # Carrega a estrutura oficial do sample_submission.csv
    sample_path = os.path.join(DATA_DIR, "sample_submission.csv")
    if os.path.exists(sample_path):
        sub = pd.read_csv(sample_path)
    else:
        # Fallback caso sample_submission.csv não esteja presente na execução local
        sub = pd.DataFrame({'id': test_df['id']})

    # Atualiza com as probabilidades do Ensemble (5 Folds + TTA)
    sub['winner_model_a'] = final_predictions[:, 0]
    sub['winner_model_b'] = final_predictions[:, 1]
    sub['winner_tie']     = final_predictions[:, 2]

    # Salva o arquivo final de submissão
    sub.to_csv(OUTPUT_PATH, index=False)
    print("\n>>> Arquivo 'submission.csv' gerado e validado com sucesso! <<<")
    print(sub.head())

if __name__ == "__main__":
    main()