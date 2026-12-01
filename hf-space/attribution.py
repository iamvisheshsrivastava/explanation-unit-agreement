"""Subword-level attribution scores for a masked-token-prediction task.

Owned by Claude's half of the project (see INTERFACES.md). Produces the
JSON contract that src/aggregate.py (ChatGPT's half) consumes. Nothing in
this file should assume anything about words or syntactic spans -- that
is the other half's job.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

import torch
from transformers import AutoModelForMaskedLM, AutoTokenizer


@dataclass
class TokenAttribution:
    subword: str
    word_index: int


def load_model(model_name: str):
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForMaskedLM.from_pretrained(model_name)
    model.eval()
    return tokenizer, model


def _whitespace_word_spans(text: str) -> list[tuple[int, int]]:
    """Character (start, end) span of each whitespace-separated word in text.

    This is the word boundary the contract (INTERFACES.md) promises -- plain
    text.split() boundaries, NOT the tokenizer's own word_ids(), which treats
    punctuation as separate pseudo-words and would disagree with the other
    half's validate_record (which checks against text.split()).
    """
    spans = []
    i = 0
    for word in text.split():
        start = text.index(word, i)
        end = start + len(word)
        spans.append((start, end))
        i = end
    return spans


def _word_indices_for_offsets(encoding, text: str) -> list[int | None]:
    """Map each subword token (excluding specials) to a whitespace-word index."""
    word_spans = _whitespace_word_spans(text)
    offsets = encoding["offset_mapping"][0].tolist()
    word_ids: list[int | None] = []
    for start, end in offsets:
        if start == end:
            word_ids.append(None)  # special token
            continue
        word_idx = next(
            (i for i, (ws, we) in enumerate(word_spans) if start < we and end > ws),
            None,
        )
        word_ids.append(word_idx)
    return word_ids


def pick_mask_position(word_ids: list[int | None], rng: random.Random) -> int:
    """Pick a single-subword content word to mask, not the first/last word.

    Restricted to words made of exactly one subword token: masking a
    multi-subword word would require multiple [MASK] positions, and the
    contract requires every subword of the masked word to be absent from
    `tokens` -- only achievable cleanly when one [MASK] covers the whole word.
    """
    counts: dict[int, int] = {}
    for w in word_ids:
        if w is not None:
            counts[w] = counts.get(w, 0) + 1
    single_subword_words = sorted(idx for idx, count in counts.items() if count == 1)
    all_words = sorted(counts)
    # avoid masking the very first or very last word so there's context on both sides
    interior = set(all_words[1:-1]) if len(all_words) > 2 else set(all_words)
    candidates = [w for w in single_subword_words if w in interior] or single_subword_words or all_words
    return rng.choice(candidates)


def gradient_saliency(model, inputs_embeds, attention_mask, target_id, mask_pos) -> torch.Tensor:
    inputs_embeds = inputs_embeds.clone().detach().requires_grad_(True)
    outputs = model(inputs_embeds=inputs_embeds, attention_mask=attention_mask)
    logits = outputs.logits[0, mask_pos]
    score = logits[target_id]
    score.backward()
    # L2 norm of the gradient at each token position as its saliency
    grad = inputs_embeds.grad[0]
    saliency = grad.norm(dim=-1)
    return saliency.detach()


def integrated_gradients(model, embed_layer, input_ids, attention_mask, target_id, mask_pos, steps: int = 20) -> torch.Tensor:
    baseline_id = embed_layer.weight.shape[0] - 1  # arbitrary stable baseline token id fallback
    with torch.no_grad():
        input_embeds = embed_layer(input_ids)
        baseline_embeds = torch.zeros_like(input_embeds)

    total_grads = torch.zeros(input_embeds.shape[1])
    for step in range(1, steps + 1):
        alpha = step / steps
        interpolated = baseline_embeds + alpha * (input_embeds - baseline_embeds)
        interpolated = interpolated.clone().detach().requires_grad_(True)
        outputs = model(inputs_embeds=interpolated, attention_mask=attention_mask)
        score = outputs.logits[0, mask_pos, target_id]
        model.zero_grad()
        score.backward()
        grad = interpolated.grad[0]
        total_grads += grad.norm(dim=-1).detach()

    avg_grads = total_grads / steps
    diff_norm = (input_embeds[0] - baseline_embeds[0]).norm(dim=-1)
    return (avg_grads * diff_norm).detach()


def perturbation_importance(model, tokenizer, input_ids, attention_mask, target_id, mask_pos) -> torch.Tensor:
    with torch.no_grad():
        base_logits = model(input_ids=input_ids, attention_mask=attention_mask).logits
        base_score = base_logits[0, mask_pos, target_id].item()

    seq_len = input_ids.shape[1]
    scores = torch.zeros(seq_len)
    unk_id = tokenizer.unk_token_id if tokenizer.unk_token_id is not None else tokenizer.pad_token_id

    for pos in range(seq_len):
        if pos == mask_pos:
            continue
        special_ids = set(tokenizer.all_special_ids)
        if input_ids[0, pos].item() in special_ids:
            continue
        perturbed = input_ids.clone()
        perturbed[0, pos] = unk_id
        with torch.no_grad():
            logits = model(input_ids=perturbed, attention_mask=attention_mask).logits
            new_score = logits[0, mask_pos, target_id].item()
        scores[pos] = abs(base_score - new_score)

    return scores


def compute_attributions_for_sentence(
    text: str,
    language: str,
    sentence_id: str,
    tokenizer,
    model,
    rng: random.Random,
) -> dict:
    encoding = tokenizer(text, return_tensors="pt", return_offsets_mapping=True)
    word_ids = _word_indices_for_offsets(encoding, text)

    input_ids = encoding["input_ids"]
    attention_mask = encoding["attention_mask"]

    mask_word_idx = pick_mask_position(word_ids, rng)
    # pick the first subword position belonging to that word as the mask position
    mask_pos = next(i for i, w in enumerate(word_ids) if w == mask_word_idx)
    target_id = input_ids[0, mask_pos].item()

    masked_input_ids = input_ids.clone()
    masked_input_ids[0, mask_pos] = tokenizer.mask_token_id

    embed_layer = model.get_input_embeddings()
    with torch.no_grad():
        inputs_embeds = embed_layer(masked_input_ids)

    grad_scores = gradient_saliency(model, inputs_embeds, attention_mask, target_id, mask_pos)
    ig_scores = integrated_gradients(model, embed_layer, masked_input_ids, attention_mask, target_id, mask_pos)
    pert_scores = perturbation_importance(model, tokenizer, masked_input_ids, attention_mask, target_id, mask_pos)

    tokens_out = []
    grad_out, ig_out, pert_out = [], [], []
    special_ids = set(tokenizer.all_special_ids)
    for i, (tok_id, w_idx) in enumerate(zip(input_ids[0].tolist(), word_ids)):
        if i == mask_pos or tok_id in special_ids or w_idx is None:
            continue
        subword = tokenizer.convert_ids_to_tokens([tok_id])[0]
        tokens_out.append({"subword": subword, "word_index": w_idx})
        grad_out.append(round(grad_scores[i].item(), 6))
        ig_out.append(round(ig_scores[i].item(), 6))
        pert_out.append(round(pert_scores[i].item(), 6))

    return {
        "sentence_id": sentence_id,
        "language": language,
        "text": text,
        "masked_word_index": mask_word_idx,
        "tokens": tokens_out,
        "scores": {
            "gradient_saliency": grad_out,
            "integrated_gradients": ig_out,
            "perturbation": pert_out,
        },
    }
