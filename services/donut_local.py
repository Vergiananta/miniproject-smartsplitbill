import re
from transformers import DonutProcessor, VisionEncoderDecoderModel, infer_device

_donut_processor = None
_donut_model = None

def donut_local_extract(image) -> str:
    global _donut_processor, _donut_model
    if _donut_processor is None or _donut_model is None:
        _donut_processor = DonutProcessor.from_pretrained("naver-clova-ix/donut-base-finetuned-cord-v2")
        _donut_model = VisionEncoderDecoderModel.from_pretrained("naver-clova-ix/donut-base-finetuned-cord-v2")
        device = infer_device()
        _donut_model.to(device)
    task_prompt = "<s_cord-v2>"
    decoder_input_ids = _donut_processor.tokenizer(task_prompt, add_special_tokens=False, return_tensors="pt").input_ids
    pixel_values = _donut_processor(image, return_tensors="pt").pixel_values
    outputs = _donut_model.generate(
        pixel_values.to(_donut_model.device),
        decoder_input_ids=decoder_input_ids.to(_donut_model.device),
        max_length=_donut_model.decoder.config.max_position_embeddings,
        pad_token_id=_donut_processor.tokenizer.pad_token_id,
        eos_token_id=_donut_processor.tokenizer.eos_token_id,
        use_cache=True,
        bad_words_ids=[[ _donut_processor.tokenizer.unk_token_id ]],
        return_dict_in_generate=True,
    )
    sequence = _donut_processor.batch_decode(outputs.sequences)[0]
    sequence = sequence.replace(_donut_processor.tokenizer.eos_token, "").replace(_donut_processor.tokenizer.pad_token, "")
    sequence = re.sub(r"<.*?>", "", sequence, count=1).strip()
    parsed = _donut_processor.token2json(sequence)
    import json
    return json.dumps(parsed)