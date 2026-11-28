#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Современные модули анализатора (апгрейд 07.08.2026): MAEST-жанр, Beat This!, BS-RoFormer.
# Каждый модуль — отдельный запуск (не смешивать essentia-tf и torch в одном процессе без нужды).
# ИСПОЛЬЗОВАНИЕ:
#   python3 modern.py maest <audio.wav16k|mp3>      # жанр Discogs-400 (точнее EffNet)
#   python3 modern.py beats <audio.mp3>             # beat_this: сетка/downbeats/метр
#   python3 modern.py separate <audio.mp3> <outdir> # BS-RoFormer вокал/инструментал
import sys, json, os
MODELS=os.path.join(os.path.dirname(os.path.abspath(__file__)),'models')

def maest(path):
    import essentia.standard as es, numpy as np
    audio=es.MonoLoader(filename=path, sampleRate=16000, resampleQuality=4)()
    pr=es.TensorflowPredictMAEST(graphFilename=os.path.join(MODELS,'discogs-maest-30s-pw-1.pb'),
        input='serving_default_melspectrogram', output='StatefulPartitionedCall:0')(audio)
    m=json.load(open(os.path.join(MODELS,'discogs-maest-30s-pw-1.json'))); classes=m['classes']
    mean=np.array(pr).mean(axis=0).ravel(); idx=np.argsort(mean)[::-1][:8]
    return {classes[i]:round(float(mean[i]),3) for i in idx}

def beats(path):
    from beat_this.inference import File2Beats
    import numpy as np
    f2b=File2Beats(checkpoint_path=os.path.join(MODELS,'beat_this-final0.ckpt'), device="cpu", dbn=False)
    b,db=f2b(path); b=np.array(b); db=np.array(db)
    return {"beats_n":int(len(b)),"downbeats_n":int(len(db)),
            "bpm_grid":round(60/np.median(np.diff(b)),1) if len(b)>2 else None,
            "bar_period_s":round(float(np.median(np.diff(db))),2) if len(db)>2 else None,
            "beats_per_bar_median":(round((60/np.median(np.diff(b)))*np.median(np.diff(db))/60,1)
                                     if len(b)>2 and len(db)>2 else None)}

def separate(path,outdir):
    from audio_separator.separator import Separator
    s=Separator(output_dir=outdir, output_format="wav")
    s.load_model(model_filename="model_bs_roformer_ep_317_sdr_12.9755.ckpt")
    return {"files":s.separate(path)}


def flamingo(path, prompt=None, token=None):
    """Слуховой голос: nvidia/music-flamingo через HF Space API (gradio_client).
    Токен НЕ обязателен (анонимная квота ZeroGPU мала); файл токена: .hf_token
    (B-2 15.09.2026; раньше .hf_token в контейнере). Значение токена не печатать!"""
    import os
    from gradio_client import Client, handle_file
    if token is None:
        tf=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),"env",".hf_token")
        if os.path.exists(tf): token=open(tf).read().strip() or None
    if prompt is None:
        prompt=("Analyze this track precisely: 1) key and mode, 2) main chord progression with roman numerals, "
                "3) tempo (BPM) and meter/time signature, 4) lead instruments and which instrument carries the "
                "main melody, 5) vocal type and layering, 6) song structure with timestamps, 7) genre and mood. "
                "Be specific and concise.")
    try:
        c=Client("nvidia/music-flamingo", token=token, verbose=False)
    except TypeError:
        c=Client("nvidia/music-flamingo", hf_token=token, verbose=False)  # старый API gradio_client<1.0
    return c.predict(audio_path=handle_file(path), youtube_url="", prompt_text=prompt, api_name="/infer")

def flamingo_deep(path, dsp_facts=None, token=None):
    """ДВУХПРОХОДНЫЙ опрос Flamingo (стандарт кампании).
    Проход 1: общий структурированный разбор (7 пунктов).
    Проход 2: уточняющие вопросы-вызовы по осям, где нейро-слушатели чаще всего ошибаются
    и/или где проход 1 разошёлся с нашим DSP (dsp_facts — словарь наших замеров для
    формулировки вызовов; сами ответы DSP модели НЕ подсказываем, чтобы не наводить).
    Space /infer — без памяти между вызовами, поэтому проход 2 = новые сфокусированные
    прослушивания. Возвращает {"pass1":..., "pass2":{вопрос:ответ}}."""
    p1=flamingo(path, token=token)
    challenges=[
      # лид-инструмент: атака и вибрато — то, что путает и головы, и LLM
      ("lead_instrument",
       "Focus ONLY on the instrument that carries the main melody. Listen to the note onsets: "
       "do they have the percussive hammer-strike attack of a piano, or a soft breathy sustained "
       "onset with slow vibrato like a flute or a voice? Answer which instrument leads the melody "
       "and describe its attack and vibrato. Ignore the accompaniment."),
      # метр: заставляем считать
      ("meter",
       "Count the beats within each measure of this track by following the accents. "
       "Is it grouped in 3 (waltz-like, ONE-two-three) or in 4 (ONE-two-three-four)? "
       "Tap along mentally before answering. Answer with the time signature and explain "
       "which accents led you to it."),
      # вокал: лид vs хор
      ("vocal_lead",
       "Is there a single female lead voice distinct from the background choir, even if wordless? "
       "Describe the lead voice register and how many vocal layers you hear."),
    ]
    p2={}
    for key,q in challenges:
        try: p2[key]=flamingo(path, prompt=q, token=token)
        except Exception as e: p2[key]="ERROR: "+str(e)[:200]
    return {"pass1":p1,"pass2":p2}

if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='maest': print(json.dumps(maest(sys.argv[2]),ensure_ascii=False))
    elif cmd=='beats': print(json.dumps(beats(sys.argv[2])))
    elif cmd=='separate': print(json.dumps(separate(sys.argv[2],sys.argv[3])))
    elif cmd=='flamingo': print(flamingo(sys.argv[2], prompt=(sys.argv[3] if len(sys.argv)>3 else None)))
    elif cmd=='flamingo_deep': print(json.dumps(flamingo_deep(sys.argv[2]),ensure_ascii=False,indent=1))
