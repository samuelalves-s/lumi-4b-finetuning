import json
import torch
from torch.utils.data import Dataset
import numpy as np

def parse_text_column(val):
    """
    Converte a string JSON (ex: '["mens 1", "mens 2"]') numa única string limpa.
    Se a conversa tiver vários turnos, une as mensagens com quebra de linha.
    """
    if isinstance(val, str):
        val = val.strip()
        if val.startswith("[") and val.endswith("]"):
            try:
                parsed = json.loads(val)
                if isinstance(parsed, list):
                    return "\n".join([str(item) for item in parsed])
            except json.JSONDecodeError:
                pass
    return str(val)

def format_input(prompt, resp_a, resp_b, tokenizer, max_len=512):
    """
    Trunca proporcionalmente Prompt (30%), Response A (35%) e Response B (35%).
    """
    # Parse das conversas multi-turn
    prompt_str = parse_text_column(prompt)
    resp_a_str = parse_text_column(resp_a)
    resp_b_str = parse_text_column(resp_b)

    budget = max_len - 20
    p_budget = int(budget * 0.30)
    r_budget = int(budget * 0.35)

    p_ids = tokenizer.encode(prompt_str, add_special_tokens=False)[:p_budget]
    a_ids = tokenizer.encode(resp_a_str, add_special_tokens=False)[:r_budget]
    b_ids = tokenizer.encode(resp_b_str, add_special_tokens=False)[:r_budget]

    clean_p = tokenizer.decode(p_ids)
    clean_a = tokenizer.decode(a_ids)
    clean_b = tokenizer.decode(b_ids)

    return f"[PROMPT]\n{clean_p}\n\n[RESPONSE A]\n{clean_a}\n\n[RESPONSE B]\n{clean_b}"

class ArenaDataset(Dataset):
    def __init__(self, df, tokenizer, max_len=512, is_train=True):
        self.df = df.reset_index(drop=True)
        self.tokenizer = tokenizer
        self.max_len = max_len
        self.is_train = is_train

    def __len__(self):
        return len(self.df)

    def __getitem__(self, idx):
        row = self.df.iloc[idx]
        prompt, resp_a, resp_b = row['prompt'], row['response_a'], row['response_b']

        # Data Swapping (A/B) durante o treino para neutralizar o viés de posição
        swap = False
        if self.is_train and torch.rand(1).item() > 0.5:
            swap = True
            resp_a, resp_b = resp_b, resp_a

        text = format_input(prompt, resp_a, resp_b, self.tokenizer, self.max_len)
        encoding = self.tokenizer(
            text,
            max_length=self.max_len,
            padding="max_length",
            truncation=True,
            return_tensors="pt"
        )

        item = {
            'input_ids': encoding['input_ids'].squeeze(0),
            'attention_mask': encoding['attention_mask'].squeeze(0)
        }

        # Tratamento das respostas (labels) no train.csv
        if 'target' in row:
            label = int(row['target'])
        elif 'winner_model_a' in row:
            label = int(np.argmax([row['winner_model_a'], row['winner_model_b'], row['winner_tie']]))
        else:
            label = None

        if label is not None:
            if swap:
                if label == 0: label = 1
                elif label == 1: label = 0
            item['labels'] = torch.tensor(label, dtype=torch.long)

        return item