import os
import random
import numpy as np
import torch
from sklearn.metrics import log_loss

# Fixar a aleatoriedade
def seed_everything(seed=42):
    random.seed(seed)
    os.environ['PYTHONHASHSEED'] = str(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed(seed)
    torch.backends.cudnn.deterministic = True

# Calcula a métrica oficial de avaliação do desafio LMSYS
def compute_metrics(y_true, y_pred):
    """
    Calcula a Log Loss exata da competição.
    y_true: array (N,) com valores 0, 1 ou 2
    y_pred: array (N, 3) com as probabilidades que somam 1
    """
    return log_loss(y_true, y_pred, labels=[0, 1, 2])