import onnxruntime as ort, numpy as np, os
from tokenizers import Tokenizer
D=os.path.join(os.environ.get('DOTTORE_CITE_DATA', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'work', 'cite')), 'model')
so=ort.SessionOptions(); so.intra_op_num_threads=4
S=ort.InferenceSession(os.path.join(D,'model_int8.onnx'),so,providers=['CPUExecutionProvider'])
T=Tokenizer.from_file(os.path.join(D,'tokenizer.json')); T.enable_truncation(256); 
from safetensors.numpy import load_file
_d=load_file(os.path.join(D,'dense.safetensors')); W=_d['linear.weight']; B=_d['linear.bias']
INS=[i.name for i in S.get_inputs()]; OUTS=[o.name for o in S.get_outputs()]
def embed(texts,bs=32):
    out=[]
    order=sorted(range(len(texts)),key=lambda i:len(texts[i]))
    res=[None]*len(texts)
    for k in range(0,len(order),bs):
        idx=order[k:k+bs]; enc=T.encode_batch([texts[i] for i in idx])
        L=max(len(e.ids) for e in enc)
        ids=np.zeros((len(idx),L),np.int64); am=np.zeros_like(ids)
        for j,e in enumerate(enc): ids[j,:len(e.ids)]=e.ids; am[j,:len(e.ids)]=1
        feed={'input_ids':ids,'attention_mask':am}
        if 'token_type_ids' in INS: feed['token_type_ids']=np.zeros_like(ids)
        o=S.run(None,feed); d=dict(zip(OUTS,o))
        v=np.tanh(d['last_hidden_state'][:,0]@W.T+B)
        v=v/np.linalg.norm(v,axis=1,keepdims=True)
        for j,i in enumerate(idx): res[i]=v[j]
    return np.array(res,dtype=np.float32)
