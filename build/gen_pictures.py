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
if len(sys.argv) > 1: jobs = jobs[:int(sys.argv[1])]
import torch
from diffusers import AutoPipelineForText2Image
from transformers import CLIPModel, CLIPProcessor
K = 3   # candidates per picture; the one that matches the description best (CLIP) is kept
clip = CLIPModel.from_pretrained('openai/clip-vit-base-patch32').eval(); proc = CLIPProcessor.from_pretrained('openai/clip-vit-base-patch32')
pipe = AutoPipelineForText2Image.from_pretrained('stabilityai/sdxl-turbo', torch_dtype=torch.float16, variant='fp16')
# 8 GB card, 16 GB PC: the image model lives on the GPU, the two text encoders stay on the CPU, so neither memory overflows
pipe.unet.to('cuda'); pipe.vae.to('cuda', torch.float32); pipe.text_encoder.to('cpu', torch.float32); pipe.text_encoder_2.to('cpu', torch.float32)
pipe.set_progress_bar_config(disable=True)
bad = 0
for n, (dst, q, key) in enumerate(jobs, 1):
    g = torch.Generator('cpu').manual_seed(sum(map(ord, key)) * 7919 % 2**31)
    with torch.no_grad():
        pe, _, pp, _ = pipe.encode_prompt('photograph, %s, natural light, realistic, sharp focus, 35mm' % q, device=torch.device('cpu'), num_images_per_prompt=1, do_classifier_free_guidance=False)
    pe, pp = pe.to('cuda', torch.float16), pp.to('cuda', torch.float16)
    with torch.autocast('cuda', dtype=torch.float16):
      lats = [pipe(prompt_embeds=pe, pooled_prompt_embeds=pp, num_inference_steps=4, guidance_scale=0.0, width=640, height=480, generator=g, output_type='latent').images for _ in range(K)]
    # the half-precision decoder returns black frames, so decoding runs in full precision
    with torch.no_grad():
        ims = [pipe.image_processor.postprocess(pipe.vae.decode(l.float() / pipe.vae.config.scaling_factor).sample, output_type='pil')[0] for l in lats]
    ims = [im for im in ims if max(im.convert('L').getextrema()) > 12]
    if not ims:
        bad += 1; print('blank, skipped:', dst, flush=True)
        if bad > 20: sys.exit('too many blank pictures, stopping')
        continue
    with torch.no_grad():
        best = clip(**proc(text=[q[:300]], images=ims, return_tensors='pt', padding=True, truncation=True)).logits_per_image[:, 0].argmax().item()
    ims[best].resize((512, 384)).save(dst, quality=80)
    if n % 25 == 0: print(n, '/', len(jobs), flush=True)
print('done')
