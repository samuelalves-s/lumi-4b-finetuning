import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer
from peft import LoraConfig, get_peft_model, TaskType

def get_cross_encoder_model(model_name="microsoft/deberta-v3-base", num_labels=3, dtype=torch.float32):
    # fp32 por padrao: pesos LoRA e estados do AdamW precisam de fp32 (fp16 puro gera NaN no DeBERTa-v3).
    # A aceleracao vem do autocast em bf16 no loop de treino.
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForSequenceClassification.from_pretrained(
        model_name,
        num_labels=num_labels,
        torch_dtype=dtype
    )

    # Configuração LoRA para economia de VRAM
    peft_config = LoraConfig(
        task_type=TaskType.SEQ_CLS,
        r=16,
        lora_alpha=32,
        lora_dropout=0.05,
        target_modules=["query_proj", "value_proj"] if "deberta" in model_name.lower() else ["q_proj", "v_proj"],
        # O pooler do DeBERTa nasce aleatório: precisa ser treinado E salvo no adapter,
        # senão é sorteado de novo na inferência e as previsões viram ruído.
        modules_to_save=["classifier", "pooler"] if "deberta" in model_name.lower() else None,
    )

    model = get_peft_model(model, peft_config)
    return model, tokenizer