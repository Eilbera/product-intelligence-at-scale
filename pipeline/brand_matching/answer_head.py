"""Three-letter BF16 readout for the frozen yes/no/unclear production task."""
import torch

def install(engine):
    assert engine.readout.head is None
    original_head = engine.model.get_output_embeddings()
    assert original_head.bias is None
    slots = torch.tensor(engine.slot_ids[:3], device=original_head.weight.device)
    weight = original_head.weight.detach().index_select(0, slots).to(torch.bfloat16).clone()
    head = torch.nn.Linear(weight.shape[1], 3, bias=False, device=weight.device, dtype=torch.bfloat16)
    head.weight = torch.nn.Parameter(weight, requires_grad=False)
    head.register_forward_pre_hook(lambda module, args: (args[0].to(module.weight.dtype),) + tuple(args[1:]))
    head.eval()
    original_decide = engine.decide
    def readout(logits, n_slots):
        assert n_slots == 3, 'Frozen production task requires exactly three answer slots'
        # Full-vocabulary mass cannot be computed by this head; it is not used
        # in decision probabilities. Debug diagnostics are explicitly disabled.
        return logits[:3].float().tolist(), float('nan')
    def decide(request, debias=1, debug=False):
        if debug:
            raise ValueError('Full-vocabulary mass diagnostics unavailable with answer-only head')
        if any(getattr(q, 'type', None) != 'choice' or len(q.criteria) != 3 for q in request.questions.values()):
            raise ValueError('Answer-only head supports the frozen three-option choice task only')
        return original_decide(request, debias=debias, debug=False)
    engine.model.set_output_embeddings(head)
    engine._readout = readout
    engine.decide = decide
    engine.head_dtype = 'bfloat16'
    engine.info.extra['head_dtype'] = 'bfloat16'
    engine.info.extra['output_head'] = 'three_answer_slots'
    return {'dtype': str(head.weight.dtype), 'slots': engine.slot_ids[:3], 'output_rows': 3}
