"""Experimental zero-centered RMSNorm; isolated benchmark only."""
import torch,triton,triton.language as tl,types

@triton.jit
def kernel(X,W,Y,N:tl.constexpr,EPS:tl.constexpr,BLOCK:tl.constexpr):
 row=tl.program_id(0);col=tl.arange(0,BLOCK);mask=col<N
 x=tl.load(X+row*N+col,mask=mask,other=0).to(tl.float32)
 w=tl.load(W+col,mask=mask,other=0).to(tl.float32)
 variance=tl.sum(x*x,axis=0)/N
 normalized=x*tl.rsqrt(variance+EPS)
 y=normalized*(1.0+w)
 tl.store(Y+row*N+col,y,mask=mask)

def fused(x,weight,eps):
 assert x.is_cuda and weight.is_cuda and x.shape[-1]==weight.numel()
 assert x.dtype in (torch.bfloat16,torch.float32)
 contiguous=x.contiguous();n=x.shape[-1];out=torch.empty_like(contiguous)
 kernel[(x.numel()//n,)](contiguous,weight,out,n,eps,triton.next_power_of_2(n),enable_fp_fusion=False)
 return out

def install(engine):
 changed=[]
 for module in engine.model.modules():
  if type(module).__name__!='Qwen3_5RMSNorm':continue
  original=module.forward
  def forward(self,x):return fused(x,self.weight,self.eps)
  module.forward=types.MethodType(forward,module);changed.append((module,original))
 assert changed,'No RMSNorm layers found'
 def restore():
  for module,original in changed:module.forward=original
  changed.clear()
 return restore

def validate():
 results=[];torch.manual_seed(20261124)
 with torch.inference_mode():
  for dtype in [torch.bfloat16,torch.float32]:
   for rows,width in [(1,256),(128,256),(1,4096),(128,4096),(4096,4096)]:
    x=torch.randn(rows,width,device='cuda',dtype=dtype);w=torch.randn(width,device='cuda',dtype=dtype)*0.1
    xf=x.float();reference=(xf*torch.rsqrt(xf.pow(2).mean(-1,keepdim=True)+1e-6)*(1+w.float())).to(dtype)
    actual=fused(x,w,1e-6);torch.cuda.synchronize()
    torch.testing.assert_close(actual,reference,rtol=0.01 if dtype==torch.bfloat16 else 2e-5,atol=0.02 if dtype==torch.bfloat16 else 2e-6)
    results.append({'dtype':str(dtype),'rows':rows,'width':width,'max_abs_error':float((actual-reference).abs().max()),'differing_elements':int((actual!=reference).sum()),'elements':actual.numel()})
 return results
