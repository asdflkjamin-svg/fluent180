"""Generate the missing meaning pictures for decks whose items carry `imgs` paths. Local GPU (SDXL-Turbo). Resumable.
usage: python build/gen_pictures.py"""
import glob, json, os, sys
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
jobs = []
for f in sorted(glob.glob('data/words/*.json')):
    for w in json.load(open(f, encoding='utf-8')):
        for k, s in enumerate(w.get('senses', [])):
            p = (w.get('imgs') or [])[k] if k < len(w.get('imgs') or []) else None
            if p and s.get('photo') and not os.path.exists(p): jobs.append((p, s['photo'], str(w['id']) + '_' + str(k)))
print(len(jobs), 'pictures to generate', flush=True)
if not jobs: sys.exit()
import torch
from diffusers import AutoPipelineForText2Image
from transformers import CLIPModel, CLIPProcessor
K = 3   # candidates per picture; the one that matches the description best (CLIP) is kept
clip = CLIPModel.from_pretrained('openai/clip-vit-base-patch32').eval(); proc = CLIPProcessor.from_pretrained('openai/clip-vit-base-patch32')
pipe = AutoPipelineForText2Image.from_pretrained('stabilityai/sdxl-turbo', torch_dtype=torch.float16, variant='fp16')
pipe.enable_model_cpu_offload(); pipe.set_progress_bar_config(disable=True)
for n, (dst, q, key) in enumerate(jobs, 1):
    g = torch.Generator('cpu').manual_seed(sum(map(ord, key)) * 7919 % 2**31)
    ims = pipe(prompt='photograph, %s, natural light, realistic, sharp focus, 35mm' % q, num_inference_steps=4, guidance_scale=0.0, width=640, height=480, num_images_per_prompt=K, generator=g).images
    with torch.no_grad():
        best = clip(**proc(text=[q[:300]], images=ims, return_tensors='pt', padding=True, truncation=True)).logits_per_image[:, 0].argmax().item()
    ims[best].resize((512, 384)).save(dst, quality=80)
    if n % 25 == 0: print(n, '/', len(jobs), flush=True)
print('done')
