import os
import json
import pandas as pd
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from sklearn.model_selection import StratifiedKFold
from torch.optim import AdamW
from transformers import get_cosine_schedule_with_warmup

from src.utils import seed_everything, compute_metrics
from src.dataset import ArenaDataset
from src.model import get_cross_encoder_model

# ============================================================
# Hiperparâmetros: altere aqui (vale para Spark e Kaggle)
# ============================================================
MODEL_NAME = "microsoft/deberta-v3-base"
MAX_LEN = 512
BATCH_SIZE = 8
EPOCHS = 1
LR = 2e-5
NFOLDS = 2
FOLDS = None          # None = todos; ou ex. [0] para treinar só o fold 0
SAMPLE = None         # None = dataset inteiro; ou ex. 200 para um teste rápido
SEED = 42
NUM_WORKERS = 4
LOG_EVERY = 200

# Caminhos: detecta Kaggle sozinho; na Spark o sbatch define OUTPUT_DIR por job
KAGGLE_DATA = "/kaggle/input/llm-classification-finetuning"
DATA_DIR = os.environ.get("DATA_DIR", KAGGLE_DATA if os.path.isdir(KAGGLE_DATA) else ".")
OUTPUT_DIR = os.environ.get("OUTPUT_DIR", "weights")

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
# Precisão mista: bf16 onde a GPU suporta (Spark/GB10); fp16 + GradScaler na T4/P100 do Kaggle
USE_AMP = DEVICE.type == "cuda"
AMP_DTYPE = torch.bfloat16 if USE_AMP and torch.cuda.is_bf16_supported() else torch.float16

def main():
    config = {k: v for k, v in globals().items() if k.isupper() and isinstance(v, (int, float, str, list, type(None)))}
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(os.path.join(OUTPUT_DIR, "config.json"), "w") as f:
        json.dump(config, f, indent=2)
    print("Config:", json.dumps(config))
    autocast = torch.autocast("cuda", dtype=AMP_DTYPE, enabled=USE_AMP)
    scaler = torch.amp.GradScaler("cuda", enabled=USE_AMP and AMP_DTYPE == torch.float16)
    print(f"AMP: {USE_AMP} ({AMP_DTYPE}) | GradScaler: {scaler.is_enabled()}")

    # 1. Congela o seed para manter resultados reprodutíveis
    seed_everything(SEED)
    
    # 2. Carrega o conjunto de treino
    df = pd.read_csv(os.path.join(DATA_DIR, "train.csv"))
    if SAMPLE:
        df = df.sample(SAMPLE, random_state=SEED)
    print(f"Linhas de treino: {len(df)}")
    
    # 3. Converte os rótulos one-hot (winner_model_a, winner_model_b, winner_tie) para 0, 1 ou 2
    if 'winner_model_a' in df.columns:
        df['target'] = np.argmax(df[['winner_model_a', 'winner_model_b', 'winner_tie']].values, axis=1)

    # 4. Configura o Stratified K-Fold (garante que cada Fold tenha a mesma proporção de vitórias de A, B e Empates)
    skf = StratifiedKFold(n_splits=NFOLDS, shuffle=True, random_state=42)
    oof_predictions = np.zeros((len(df), 3))

    print(f"Iniciando treinamento em {NFOLDS} Folds no dispositivo: {DEVICE}...")

    for fold, (train_idx, val_idx) in enumerate(skf.split(df, df['target'])):
        if FOLDS is not None and fold not in FOLDS:
            continue
        print(f"\n========== FOLD {fold + 1}/{NFOLDS} ==========")
        train_df = df.iloc[train_idx]
        val_df = df.iloc[val_idx]

        # Instancia modelo novo e tokenizador para este Fold
        model, tokenizer = get_cross_encoder_model(MODEL_NAME)
        model.to(DEVICE)

        # Datasets PyTorch
        train_dataset = ArenaDataset(train_df, tokenizer, max_len=MAX_LEN, is_train=True)
        val_dataset = ArenaDataset(val_df, tokenizer, max_len=MAX_LEN, is_train=False)

        # DataLoaders (para iterar em lotes/batches)
        train_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True, num_workers=NUM_WORKERS)
        val_loader = DataLoader(val_dataset, batch_size=BATCH_SIZE, shuffle=False, num_workers=NUM_WORKERS)

        # Otimizador e Scheduler de Taxa de Aprendizado (Learning Rate)
        optimizer = AdamW(model.parameters(), lr=LR, weight_decay=0.01)
        total_steps = len(train_loader) * EPOCHS
        scheduler = get_cosine_schedule_with_warmup(
            optimizer, 
            num_warmup_steps=int(total_steps * 0.1), 
            num_training_steps=total_steps
        )
        criterion = nn.CrossEntropyLoss()

        best_val_loss = float('inf')

        # Loop de Épocas
        for epoch in range(EPOCHS):
            # --- FASE DE TREINO ---
            model.train()
            train_loss = 0.0
            
            for step, batch in enumerate(train_loader):
                optimizer.zero_grad()
                input_ids = batch['input_ids'].to(DEVICE)
                attention_mask = batch['attention_mask'].to(DEVICE)
                labels = batch['labels'].to(DEVICE)

                # Forward pass (bf16 autocast na GPU; pesos continuam em fp32)
                with autocast:
                    outputs = model(input_ids=input_ids, attention_mask=attention_mask)
                loss = criterion(outputs.logits.float(), labels)
                
                # Backward pass & atualização dos pesos
                scaler.scale(loss).backward()
                scaler.step(optimizer)
                scaler.update()
                scheduler.step()

                train_loss += loss.item()
                if (step + 1) % LOG_EVERY == 0:
                    print(f"  passo {step + 1}/{len(train_loader)} | loss média {train_loss/(step + 1):.4f} | lr {scheduler.get_last_lr()[0]:.2e}", flush=True)

            # --- FASE DE VALIDAÇÃO ---
            model.eval()
            val_preds = []
            with torch.no_grad():
                for batch in val_loader:
                    input_ids = batch['input_ids'].to(DEVICE)
                    attention_mask = batch['attention_mask'].to(DEVICE)
                    with autocast:
                        logits = model(input_ids=input_ids, attention_mask=attention_mask).logits.float()
                    
                    # Converte logits para probabilidades (softmax)
                    probs = torch.softmax(logits, dim=-1).cpu().numpy()
                    val_preds.append(probs)

            val_preds = np.vstack(val_preds)
            val_loss = compute_metrics(val_df['target'].values, val_preds)

            print(f"Época {epoch + 1}/{EPOCHS} | Train Loss: {train_loss/len(train_loader):.4f} | Val Log Loss: {val_loss:.4f}")

            # Salva o checkpoint se for a melhor perda de validação até agora
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                oof_predictions[val_idx] = val_preds
                model.save_pretrained(os.path.join(OUTPUT_DIR, f"deberta_fold_{fold}"))
                print(f"  salvo: {OUTPUT_DIR}/deberta_fold_{fold}")

    # Pontuação geral Out-Of-Fold (OOF) acumulada de todos os Folds
    done = oof_predictions.sum(axis=1) > 0   # só as linhas dos folds treinados
    cv_score = compute_metrics(df['target'].values[done], oof_predictions[done])
    print(f"\n>>> GERAL CV LOG LOSS: {cv_score:.4f} <<<")

if __name__ == "__main__":
    main()