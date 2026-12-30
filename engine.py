import torch
from transformers import (AutoModelForCausalLM, AutoTokenizer, GenerationConfig,
                          StoppingCriteria, StoppingCriteriaList)

STOPS = {'HumanEval':['\nclass','\ndef','\n#','\nif','\nprint'],
         'MBPP':['[DONE]'], 'GSM8K':['Question:','</s>','<|im_end|>']}

@torch.no_grad()
def convert(model, bits):
    # Symmetric weight-only round trip, 64 consecutive input channels per scale.
    changed = {}
    output = model.get_output_embeddings()
    for name, module in model.named_modules():
        if isinstance(module, torch.nn.Embedding) or module is output:
            continue
        for key, w in module.named_parameters(recurse=False):
            if w.ndim not in (2,3) or not w.is_floating_point() or key.endswith('bias'):
                continue
            if w is model.get_input_embeddings().weight or (output is not None and w is output.weight):
                continue
            if not w.is_contiguous():
                raise ValueError('Noncontiguous matrix: '+name)
            n = w.shape[-1]
            lim = 2**(bits-1)-1
            for chunk in w.view(-1,n).split(256):
                x = torch.nn.functional.pad(chunk.float(),(0,-n%64)).reshape(len(chunk),-1,64)
                scale = (x.abs().amax(-1,keepdim=True)/lim).bfloat16()
                scale[scale==0] = 1
                q = (x/scale).round().clamp(-lim,lim)
                chunk.copy_((q*scale).flatten(1)[:,:n])
            changed[name+'.'+key] = list(w.shape)
    if not changed:
        raise ValueError('No eligible weights')
    return changed

class Engine:
    def __init__(self, args):
        self.device = args.device
        self.tok = AutoTokenizer.from_pretrained(args.model, revision=args.revision, trust_remote_code=False)
        dtype = torch.float32 if args.quantization=='fp32' else torch.bfloat16
        self.model = AutoModelForCausalLM.from_pretrained(args.model, revision=args.revision,
            dtype=dtype, trust_remote_code=False, use_safetensors=True).eval()
        cfg = self.model.config
        if getattr(cfg,'quantization_config',None) or getattr(cfg,'is_encoder_decoder',False):
            raise ValueError('Expected an unquantized causal LM')
        self.changed = convert(self.model,int(args.quantization[3:])) if args.quantization.startswith('int') else {}
        self.model.to(self.device)
        self.limit = min(getattr(cfg,'max_position_embeddings',None) or 10**10,
                         self.tok.model_max_length or 10**10)
        self.bos = self.tok.bos_token_id
        if self.bos is None:
            self.bos = getattr(cfg,'bos_token_id',None)
        if isinstance(self.bos,list):
            self.bos = self.bos[0]
        self.eos = self.model.generation_config.eos_token_id
        if self.eos is None:
            self.eos = self.tok.eos_token_id

        if self.bos is None:
            self.bos = self.eos[0] if isinstance(self.eos,list) else self.eos

    def encode(self,s):
        ids = self.tok.encode(s,add_special_tokens=False)
        return ([self.bos] if self.bos is not None else [])+ids

    @torch.inference_mode()
    def predict(self,r,smoke):
        p,k = r['prompt'],r['task']
        if r['choices']:
            prefix = self.encode(p.rstrip())
            if not prefix:
                raise ValueError('BLiMP needs a BOS token')
            scores = []
            for choice in r['choices']:
                ids = self.encode(p+(' ' if p else '')+choice)
                a = len(prefix)
                if ids[:a]!=prefix or not a<len(ids)<=self.limit+1:
                    raise ValueError('Tokenizer boundary or context mismatch: '+r['id'])
                x = torch.tensor([ids],device=self.device)
                z = self.model(input_ids=x[:,:-1],use_cache=False).logits[0,a-1:].float()
                scores.append(-torch.nn.functional.cross_entropy(z,x[0,a:],reduction='sum').item())
            return {'scores':scores}
        ids = self.encode(p)
        cap = 4 if smoke else (1024 if k=='HumanEval' else 512)
        if len(ids)+cap>self.limit:
            raise ValueError('Insufficient context: '+r['id'])
        def decode(x):
            return self.tok.decode(x[0,len(ids):].tolist(),skip_special_tokens=False,
                                   clean_up_tokenization_spaces=False)
        class Stop(StoppingCriteria):
            def __call__(self,input_ids,scores,**kw):
                s = decode(input_ids)
                return any(w in s for w in STOPS[k])
        pad = self.eos[0] if isinstance(self.eos,list) else self.eos
        cfg = GenerationConfig(do_sample=False,num_beams=1,max_new_tokens=cap,
                               eos_token_id=self.eos,pad_token_id=pad)
        x = torch.tensor([ids],device=self.device)
        out = self.model.generate(input_ids=x,attention_mask=torch.ones_like(x),
                generation_config=cfg,stopping_criteria=StoppingCriteriaList([Stop()]))
        text = decode(out)
        for stop in STOPS[k]:
            text = text.split(stop,1)[0]
        return {'text':text,'tokens':out.shape[1]-len(ids)}
