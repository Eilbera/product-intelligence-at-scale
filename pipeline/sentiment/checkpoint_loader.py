"""Load published packed weights directly. No full-precision source conversion."""
import pathlib,json,torch
from safetensors import safe_open
from accelerate import init_empty_weights
from flashinfer import nvfp4_quantize,mm_fp4
from flashinfer.quantization.fp4_quantization import block_scale_interleave,SfLayout
class PackedLinear(torch.nn.Module):
 calls=0
 def __init__(self,tensors):
  super().__init__()
  for n,v in tensors.items():self.register_buffer(n,v.cuda())
  self.out_features=self.weight_packed.shape[0];self.in_features=self.weight_packed.shape[1]*2
  self.register_buffer('swizzled_scale',block_scale_interleave(self.weight_scale.view(torch.uint8).contiguous()))
  self.register_buffer('alpha',1/(self.input_global_scale*self.weight_global_scale))
 def forward(self,x):
  shape=x.shape;a=x.reshape(-1,self.in_features).contiguous()
  q,sf=nvfp4_quantize(a,self.input_global_scale,do_shuffle=False,backend='cuda',nvfp4_4over6=None)
  y=mm_fp4(q,self.weight_packed.T,sf,self.swizzled_scale,self.alpha,out_dtype=x.dtype,backend='cutlass')
  PackedLinear.calls+=1
  return y.reshape(*shape[:-1],self.out_features)
def unpack(p):
 codes=torch.stack([p&15,p>>4],-1).reshape(p.shape[0],-1).long()
 lut=torch.tensor([0,.5,1,1.5,2,3,4,6,-0.,-.5,-1,-1.5,-2,-3,-4,-6],device=p.device)
 return lut[codes]
def validate_layer(m):
 results=[]
 for rows in [1,12,73]:
  x=torch.randn(rows,m.in_features,device='cuda',dtype=torch.bfloat16)*.1
  # Decode exact saved weights and the activation quantizer output for correctness only.
  q,sf=nvfp4_quantize(x,m.input_global_scale,sfLayout=SfLayout.layout_linear,backend='cuda',nvfp4_4over6=None)
  xd=unpack(q)*(sf.view(torch.float8_e4m3fn).reshape(rows,-1).float()/m.input_global_scale).repeat_interleave(16,-1)
  wd=unpack(m.weight_packed)*(m.weight_scale.float()/m.weight_global_scale).repeat_interleave(16,-1)
  reference=xd@wd.T;actual=m(x).float()
  rel=float(torch.linalg.vector_norm(actual-reference)/torch.linalg.vector_norm(reference).clamp_min(1e-10))
  assert torch.isfinite(actual).all() and rel<.02,(rows,rel)
  results.append({'rows':rows,'relative_l2_error':rel})
 return results
def load(path,config,**kwargs):
 from transformers import Qwen3_5ForCausalLM
 path=pathlib.Path(path)
 if hasattr(config,'quantization_config'):delattr(config,'quantization_config')
 with init_empty_weights():model=Qwen3_5ForCausalLM(config)
 keys={};groups={}
 with safe_open(path/'model_backbone.safetensors',framework='pt',device='cpu') as f:
  for name in f.keys():
   target=name.replace('model.language_model.','model.')
   if '.mlp.' in target and target.rsplit('.',1)[-1] in ['weight_packed','weight_scale','weight_global_scale','input_global_scale']:
    prefix,leaf=target.rsplit('.',1);groups.setdefault(prefix,{})[leaf]=f.get_tensor(name)
   else:keys[target]=f.get_tensor(name).to(torch.bfloat16)
 assert len(groups)==96
 for prefix,tensors in groups.items():
  parent,leaf=prefix.rsplit('.',1);model.get_submodule(parent).add_module(leaf,PackedLinear(tensors))
 missing,unexpected=model.load_state_dict(keys,strict=False,assign=True)
 assert not unexpected,unexpected
 assert all(any(n.startswith(prefix+'.') for prefix in groups) for n in missing),missing
 assert not any(p.is_meta for p in model.parameters())
 model.to('cuda');model.eval()
 validation=[]
 with torch.inference_mode():
  for name in ['model.layers.0.mlp.gate_proj','model.layers.0.mlp.up_proj','model.layers.0.mlp.down_proj']:
   validation.append({'layer':name,'checks':validate_layer(model.get_submodule(name))})
 (pathlib.Path(__file__).resolve().parent/'native-layer-validation.json').write_text(json.dumps(validation,indent=2))
 return model
